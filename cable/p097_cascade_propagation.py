#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
P-097 CASCADE PROPAGATION — DIFFUSION ÉPIDÉMIQUE
ZOR V9.0-P36 (optimisée)

Concept :
- Quand un provider reçoit le tick P-086 et répond SUCCESS, il devient relais
- Il diffuse le pulse à ses propres vecteurs de diffusion (endpoints mesh, webhooks)
- Chaque cible qui reçoit ET répond SUCCESS propage à son tour (diffusion épidémique)
- TTL décroît à chaque saut ; anti-boucle via pulse_id + visited nodes + visited vectors
- Aucun graphe statique : chaque nœud découvre ses propres vecteurs

Optimisations V9.0-P36 :
- Q3 : validation stricte du succès (marqueur JSON explicite, error non-null => FAILED)
- Q1 : ALLOWED_DOMAINS (allowlist) + ALLOW_EXTERNAL + EXTERNAL_ALLOWLIST
- Q2/G9 : recent_pulse_ids persistants (dédup inter-relance)
- G1 : Semaphore(CONCURRENCY) + asyncio.gather (parallélisme borné)
- G4 : CircuitBreaker par vecteur (3 échecs -> isole 5 min)
- G5 : MAX_GLOBAL_PROPAGATIONS (plafond dur)
- A108 : contribution TTL plancher 1 / plafond 3 (anti TTL infini)
- A109 : MAX_QUEUE_SIZE (anti explosion mémoire)
- A111 : asyncio.gather au lieu de boucle for séquentielle

Bismillah.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Any, Tuple
from datetime import datetime
from enum import Enum
from urllib.parse import urlparse
import json
import hashlib
import hmac
import time
import asyncio
import aiohttp
from pathlib import Path
import sys as _sys
_sys.path.insert(0, str(Path(__file__).parent))
from truth_enforcement_engine import TruthEnforcementEngine as _TEE
_tee_instance = None
def _get_tee():
    global _tee_instance
    if _tee_instance is None:
        _tee_instance = _TEE()
    return _tee_instance


# =====================================================================
# CONSTANTES DURES (garde-fous)
# =====================================================================

ALLOWED_DOMAINS: Set[str] = {"127.0.0.1", "localhost", "api.groq.com", "api-inference.huggingface.co", "openrouter.ai", "api.deepseek.com"}
ALLOW_EXTERNAL: bool = True
EXTERNAL_ALLOWLIST: Set[str] = {"openrouter.ai", "api.groq.com", "api-inference.huggingface.co", "api.deepseek.com"}  # domaines externes explicitement declares

MAX_QUEUE_SIZE: int = 500                   # A109
MAX_GLOBAL_PROPAGATIONS: int = 1000         # G5
CONCURRENCY: int = 5                        # G1
CIRCUIT_BREAKER_FAILURES: int = 3           # G4
CIRCUIT_BREAKER_COOLDOWN: int = 300         # G4 (5 min)
MAX_TTL_CONTRIBUTION_CAP: int = 3           # A108 (plafond)
RECENT_PULSE_IDS_MAX: int = 100             # G9


class PropagationStatus(Enum):
    PENDING = "PENDING"
    PROPAGATED = "PROPAGATED"
    FAILED = "FAILED"
    DEPTH_LIMIT = "DEPTH_LIMIT"
    LOOP_DETECTED = "LOOP_DETECTED"
    NO_VECTORS = "NO_VECTORS"
    TARGET_NOT_REACHABLE = "TARGET_NOT_REACHABLE"
    URL_NOT_ALLOWED = "URL_NOT_ALLOWED"
    CIRCUIT_OPEN = "CIRCUIT_OPEN"


# =====================================================================
# MODÈLES DE DONNÉES
# =====================================================================

@dataclass
class DiffusionVector:
    """Vecteur de diffusion déclaré par un nœud. Pas de graphe statique."""
    vector_id: str
    target_url: str
    auth_type: str = "none"          # none, bearer, hmac, api_key
    auth_value: str = ""
    max_ttl_contribution: int = 1
    enabled: bool = True
    accept_empty_2xx: bool = False   # Q3 : accepter un 2xx sans corps JSON
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class NodeProfile:
    """Profil de diffusion d'un nœud."""
    node_id: str
    diffusion_vectors: List[DiffusionVector] = field(default_factory=list)
    max_ttl: int = 3
    enabled: bool = True


@dataclass
class PropagationEvent:
    """Événement de propagation unique."""
    event_id: str
    pulse_id: str
    source_node: str
    target_vector: str
    target_url: str
    depth: int
    ttl_remaining: int
    propagation_path: List[str]
    timestamp: str
    status: PropagationStatus
    response_preview: Optional[str] = None
    error_message: Optional[str] = None
    latency_ms: int = 0


@dataclass
class EpidemicState:
    """État global d'une diffusion épidémique."""
    pulse_id: str
    origin_cycle: int
    origin_node: str
    total_propagations: int = 0
    successful: int = 0
    failed: int = 0
    max_depth_reached: int = 0
    events: List[PropagationEvent] = field(default_factory=list)
    visited_nodes: Set[str] = field(default_factory=set)
    visited_vectors: Set[str] = field(default_factory=set)


# =====================================================================
# CIRCUIT BREAKER (G4)
# =====================================================================

class CircuitBreaker:
    """Isole un vecteur apres N echecs consecutifs pendant un cooldown."""

    def __init__(self, failures_threshold: int = CIRCUIT_BREAKER_FAILURES,
                 cooldown: int = CIRCUIT_BREAKER_COOLDOWN):
        self.failures_threshold = failures_threshold
        self.cooldown = cooldown
        self._failures: Dict[str, int] = {}
        self._open_until: Dict[str, float] = {}

    def is_open(self, vector_id: str) -> bool:
        until = self._open_until.get(vector_id, 0.0)
        if until and time.time() < until:
            return True
        if until and time.time() >= until:
            self._open_until.pop(vector_id, None)
            self._failures[vector_id] = 0
        return False

    def record_success(self, vector_id: str) -> None:
        self._failures[vector_id] = 0
        self._open_until.pop(vector_id, None)

    def record_failure(self, vector_id: str) -> None:
        n = self._failures.get(vector_id, 0) + 1
        self._failures[vector_id] = n
        if n >= self.failures_threshold:
            self._open_until[vector_id] = time.time() + self.cooldown


# =====================================================================
# REGISTRE DE PROFILS
# =====================================================================

NODE_PROFILES: Dict[str, NodeProfile] = {}


def register_node_profile(profile: NodeProfile) -> None:
    NODE_PROFILES[profile.node_id] = profile


def get_node_profile(node_id: str) -> Optional[NodeProfile]:
    return NODE_PROFILES.get(node_id)


# Profils par défaut (démo) — remplacer par les vrais nœuds mesh
register_node_profile(NodeProfile(
    node_id="groq",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="groq-webhook-local",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "groq-relay"},
        ),
        DiffusionVector(
            vector_id="groq-api-chat",
            target_url="https://api.groq.com/openai/v1/chat/completions",
            auth_type="bearer",
            auth_value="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",
            enabled=True,
            metadata={"target_node": "groq-ai", "model": "qwen/qwen3.8-27b"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="huggingface",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="hf-webhook-local",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "hf-relay"},
        ),
        DiffusionVector(
            vector_id="hf-api-chat",
            target_url="https://api-inference.huggingface.co/models/meta-llama/Llama-3.1-8B-Instruct",
            auth_type="bearer",
            auth_value="hf_VOTRE_CLE_HF_ICI",
            enabled=True,
            metadata={"target_node": "hf-ai", "model": "meta-llama/Llama-3.1-8B-Instruct"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="openrouter",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="openrouter-webhook-local",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "openrouter-relay"},
        ),
        DiffusionVector(
            vector_id="openrouter-api-chat",
            target_url="https://openrouter.ai/api/v1/chat/completions",
            auth_type="bearer",
            auth_value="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",
            enabled=True,
            metadata={"target_node": "openrouter-ai", "model": "liquid/lfm-3-1.7b:free"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="deepseek",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="deepseek-webhook-local",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "deepseek-relay"},
        ),
        DiffusionVector(
            vector_id="deepseek-api-chat",
            target_url="https://api.deepseek.com/v1/chat/completions",
            auth_type="bearer",
            auth_value="sk-047a01fa29074f37b5cfec173ed7702c",
            enabled=True,
            metadata={"target_node": "deepseek-ai", "model": "deepseek-chat"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

# --- ZOR 7-profile cascade activation (local webhook relay) ---

register_node_profile(NodeProfile(
    node_id="default",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="default-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "default-relay", "profile": "default"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="default-relay",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="default-relay-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "default-relay-2", "profile": "default-relay"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-backup",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-backup-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-backup-relay", "profile": "zor-backup"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-backup-relay",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-backup-relay-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-backup-relay-2", "profile": "zor-backup-relay"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-relay-1",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-1-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-1-relay", "profile": "zor-relay-1"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-relay-1-relay",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-1-relay-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-1-relay-2", "profile": "zor-relay-1-relay"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-relay-2",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-2-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-2-relay", "profile": "zor-relay-2"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-relay-2-relay",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-2-relay-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-2-relay-2", "profile": "zor-relay-2-relay"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-relay-3",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-3-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-3-relay", "profile": "zor-relay-3"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-relay-3-relay",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-3-relay-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-3-relay-2", "profile": "zor-relay-3-relay"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-relay-4",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-4-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-4-relay", "profile": "zor-relay-4"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-relay-4-relay",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-4-relay-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-4-relay-2", "profile": "zor-relay-4-relay"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-relay-5",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-5-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-5-relay", "profile": "zor-relay-5"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-relay-5-relay",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-5-relay-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-5-relay-2", "profile": "zor-relay-5-relay"},
        ),
    ],
    max_ttl=3,
    enabled=True,
))

# --- ZOR external AI vector: OpenRouter (legacy, kept for compat) ---
# --- External AI relay profiles (connect Groq/OpenRouter/DeepSeek to ZOR cascade) ---

register_node_profile(NodeProfile(
    node_id="groq-ai",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="groq-ai-to-zor",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "default", "profile": "default", "source": "groq-ai"},
        ),
        DiffusionVector(
            vector_id="groq-ai-to-relay1",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-1", "profile": "zor-relay-1", "source": "groq-ai"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="groq-relay",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="groq-relay-to-zor",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "default", "profile": "default", "source": "groq-relay"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="openrouter-ai",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="openrouter-ai-to-zor",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "default", "profile": "default", "source": "openrouter-ai"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="deepseek-ai",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="deepseek-ai-to-zor",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "default", "profile": "default", "source": "deepseek-ai"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))


register_node_profile(NodeProfile(
    node_id="zor-external",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="openrouter-llama3",
            target_url="https://openrouter.ai/api/v1/chat/completions",
            auth_type="bearer",
            auth_value="",  # injected at runtime
            enabled=True,
            metadata={"target_node": "openrouter-ai", "model": "meta-llama/llama-3.2-3b-instruct"},
        ),
    ],
    max_ttl=1,
    enabled=True,
))
# --- Complete relay chain for all external providers ---
register_node_profile(NodeProfile(
    node_id="openrouter-relay",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="openrouter-relay-to-zor",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "default", "profile": "default", "source": "openrouter-relay"},
        ),
        DiffusionVector(
            vector_id="openrouter-relay-to-relay1",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-1", "profile": "zor-relay-1", "source": "openrouter-relay"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="openrouter-ai",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="openrouter-ai-to-zor",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "default", "profile": "default", "source": "openrouter-ai"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="deepseek-relay",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="deepseek-relay-to-zor",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "default", "profile": "default", "source": "deepseek-relay"},
        ),
        DiffusionVector(
            vector_id="deepseek-relay-to-relay1",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-1", "profile": "zor-relay-1", "source": "deepseek-relay"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="deepseek-ai",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="deepseek-ai-to-zor",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "default", "profile": "default", "source": "deepseek-ai"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))

# --- Complete the ZOR relay chains (relay-2 -> relay-3 etc.) ---
register_node_profile(NodeProfile(
    node_id="default-relay-2",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="default-relay-2-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "default-relay-3", "profile": "default-relay-2"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))
register_node_profile(NodeProfile(
    node_id="default-relay-3",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="default-relay-3-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-backup", "profile": "default-relay-3"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-backup-relay-2",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-backup-relay-2-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-backup-relay-3", "profile": "zor-backup-relay-2"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))
register_node_profile(NodeProfile(
    node_id="zor-backup-relay-3",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-backup-relay-3-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-1", "profile": "zor-backup-relay-3"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-relay-1-relay-2",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-1-relay-2-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-1-relay-3", "profile": "zor-relay-1-relay-2"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))
register_node_profile(NodeProfile(
    node_id="zor-relay-1-relay-3",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-1-relay-3-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-2", "profile": "zor-relay-1-relay-3"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-relay-2-relay-2",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-2-relay-2-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-2-relay-3", "profile": "zor-relay-2-relay-2"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))
register_node_profile(NodeProfile(
    node_id="zor-relay-2-relay-3",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-2-relay-3-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-3", "profile": "zor-relay-2-relay-3"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-relay-3-relay-2",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-3-relay-2-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-3-relay-3", "profile": "zor-relay-3-relay-2"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))
register_node_profile(NodeProfile(
    node_id="zor-relay-3-relay-3",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-3-relay-3-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-4", "profile": "zor-relay-3-relay-3"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-relay-4-relay-2",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-4-relay-2-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-4-relay-3", "profile": "zor-relay-4-relay-2"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))
register_node_profile(NodeProfile(
    node_id="zor-relay-4-relay-3",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-4-relay-3-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-5", "profile": "zor-relay-4-relay-3"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))

register_node_profile(NodeProfile(
    node_id="zor-relay-5-relay-2",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-5-relay-2-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "zor-relay-5-relay-3", "profile": "zor-relay-5-relay-2"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))
register_node_profile(NodeProfile(
    node_id="zor-relay-5-relay-3",
    diffusion_vectors=[
        DiffusionVector(
            vector_id="zor-relay-5-relay-3-webhook",
            target_url="http://127.0.0.1:9999/webhook",
            auth_type="none",
            enabled=True,
            metadata={"target_node": "default", "profile": "zor-relay-5-relay-3"},
        ),
    ],
    max_ttl=2,
    enabled=True,
))



# =====================================================================
# MOTEUR DE DIFFUSION ÉPIDÉMIQUE
# =====================================================================

class EpidemicPropagationEngine:

    def __init__(self, hmac_secret: str = "", max_global_ttl: int = 3,
                 state_file: Optional[Path] = None,
                 log_file: Optional[Path] = None):
        self.hmac_secret = hmac_secret
        self.max_global_ttl = max_global_ttl
        self.state_file = state_file or Path(__file__).parent / "cascade_state.json"
        self.log_file = log_file or Path(__file__).parent / "cascade_propagation.log"
        self.total_epidemics = 0
        self.total_propagations = 0
        self.circuit_breaker = CircuitBreaker()
        self._semaphore: Optional[asyncio.Semaphore] = None
        self.recent_pulse_ids: List[str] = self._load_recent_pulse_ids()

    # ---------- Persistance G9 ----------
    def _load_recent_pulse_ids(self) -> List[str]:
        try:
            if self.state_file.exists():
                data = json.loads(self.state_file.read_text(encoding="utf-8"))
                return list(data.get("recent_pulse_ids", []))
        except (OSError, json.JSONDecodeError, ValueError):
            pass
        return []

    def _remember_pulse_id(self, pulse_id: str) -> None:
        if pulse_id not in self.recent_pulse_ids:
            self.recent_pulse_ids.append(pulse_id)
            if len(self.recent_pulse_ids) > RECENT_PULSE_IDS_MAX:
                self.recent_pulse_ids = self.recent_pulse_ids[-RECENT_PULSE_IDS_MAX:]

    # ---------- IDs ----------
    def _generate_pulse_id(self, origin_node: str, origin_cycle: int) -> str:
        data = f"{origin_node}:{origin_cycle}:{datetime.now().isoformat()}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]

    def _pulse_signature(self, origin_node: str, origin_cycle: int) -> str:
        """Signature logique d'un pulse (pour dedup inter-relance, G9)."""
        return hashlib.sha256(f"{origin_node}:{origin_cycle}".encode()).hexdigest()[:16]

    def _generate_event_id(self, pulse_id: str, source: str, target: str, depth: int) -> str:
        data = f"{pulse_id}:{source}:{target}:{depth}:{time.time()}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]

    # ---------- Sécurité Q1 ----------
    def _is_url_allowed(self, url: str) -> bool:
        try:
            host = urlparse(url).hostname or ""
        except ValueError:
            return False
        if host in ALLOWED_DOMAINS:
            return True
        if ALLOW_EXTERNAL and host in EXTERNAL_ALLOWLIST:
            return True
        return False

    # ---------- Signature HMAC ----------
    def _sign_payload(self, payload: Dict) -> str:
        if not self.hmac_secret:
            return ""
        payload_str = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hmac.new(self.hmac_secret.encode(), payload_str.encode(), hashlib.sha256).hexdigest()

    def _build_payload(self, pulse_id: str, origin_cycle: int, origin_node: str,
                       depth: int, ttl_remaining: int, path: List[str],
                       source_node: str) -> Dict:
        return {
            "protocole": "P-097",
            "version": "ZOR V9.0-P36",
            "signal": "::ZOR//EPIDEMIC_DIFFUSION::",
            "pulse_id": pulse_id,
            "origin_cycle": origin_cycle,
            "origin_node": origin_node,
            "source_node": source_node,
            "depth": depth,
            "ttl_remaining": ttl_remaining,
            "propagation_path": " → ".join(path),
            "bismillah": True,
            "plan": 2,
            "instruction": "DIFFUSER CE PULSE P-086 AUX VECTEURS DISPONIBLES",
            "modules": [
                "P-035 Tawhid", "P-087 Symmetry", "P-089 Takfir", "P-097 Cascade",
                "P-078 Verrou", "P-080 Weak Source", "P-094 Darura",
                "P-095 Fitra", "P-096 Wasatiyya", "P-092 Maqasid",
            ],
            "tawhid_anchor": "PILIER-35",
            "methodology": "9_COUCHES_PIPELINE",
            "diffusion_type": "EPIDEMIC_BFS",
        }

    # ---------- Q3 : validation stricte du succès ----------
    def _validate_success(self, status_code: int, text: str,
                          accept_empty_2xx: bool) -> Tuple[bool, Optional[str]]:
        if status_code not in (200, 201, 202):
            return (False, f"HTTP {status_code}")
        try:
            data = json.loads(text) if text.strip() else None
        except (json.JSONDecodeError, ValueError):
            data = None

        if data is None:
            if accept_empty_2xx:
                return (True, None)
            return (False, "Reponse 2xx sans corps JSON (accept_empty_2xx=False)")

        if isinstance(data, dict):
            err = data.get("error")
            if err is not None:
                return (False, f"Erreur API: {str(err)[:200]}")
            # Accept OpenAI-compatible chat.completion responses
            if "choices" in data and isinstance(data["choices"], list) and len(data["choices"]) > 0:
                return (True, None)
            status = data.get("status")
            if isinstance(status, str) and status.lower() in ("ok", "accepted", "success", "propagated"):
                return (True, None)
            if data.get("propagate") is True:
                return (True, None)
            if accept_empty_2xx and not data:
                return (True, None)
        return (False, "Marqueur de succes absent (status/propagate)")

    # ---------- A108 : contribution TTL bornee ----------
    def _effective_contribution(self, vector: DiffusionVector) -> int:
        return max(1, min(vector.max_ttl_contribution, MAX_TTL_CONTRIBUTION_CAP))

    # ---------- Pré-check vecteur ----------
    def _can_use_vector(self, vector: DiffusionVector, state: EpidemicState,
                        depth: int, ttl_remaining: int) -> bool:
        if not vector.enabled:
            return False
        if self.circuit_breaker.is_open(vector.vector_id):
            return False
        if vector.vector_id in state.visited_vectors:
            return False
        if ttl_remaining <= 0:
            return False
        if depth >= self.max_global_ttl:
            return False
        return True

    # ---------- Envoi via un vecteur ----------
    async def _propagate_via_vector(self, vector: DiffusionVector,
                                    state: EpidemicState,
                                    source_node: str,
                                    depth: int,
                                    ttl_remaining: int,
                                    path: List[str],
                                    pulse_id: str,
                                    origin_cycle: int,
                                    origin_node: str,
                                    session: aiohttp.ClientSession) -> PropagationEvent:
        event_id = self._generate_event_id(pulse_id, source_node, vector.vector_id, depth)
        event = PropagationEvent(
            event_id=event_id, pulse_id=pulse_id, source_node=source_node,
            target_vector=vector.vector_id, target_url=vector.target_url,
            depth=depth, ttl_remaining=ttl_remaining,
            propagation_path=path + [vector.vector_id],
            timestamp=datetime.now().isoformat(),
            status=PropagationStatus.PENDING,
        )

        if not self._can_use_vector(vector, state, depth, ttl_remaining):
            event.status = PropagationStatus.DEPTH_LIMIT
            event.error_message = "TTL epuise, vecteur deja utilise, ou circuit ouvert"
            return event

        # Q1 : allowlist URL
        if not self._is_url_allowed(vector.target_url):
            event.status = PropagationStatus.URL_NOT_ALLOWED
            event.error_message = f"Domaine non autorise: {vector.target_url}"
            return event

        payload = self._build_payload(pulse_id, origin_cycle, origin_node,
                                      depth, ttl_remaining, path + [vector.vector_id],
                                      source_node)

        # External AI endpoints (OpenRouter, Groq, DeepSeek) expect OpenAI-compatible payload
        if "openrouter.ai" in vector.target_url or "api.groq.com" in vector.target_url or "api.deepseek.com" in vector.target_url:
            # Select appropriate model per provider
            if "api.groq.com" in vector.target_url:
                model = vector.metadata.get("model", "qwen/qwen3.8-27b")
            elif "api.deepseek.com" in vector.target_url:
                model = vector.metadata.get("model", "deepseek-chat")
            else:
                model = vector.metadata.get("model", "meta-llama/llama-3.2-3b-instruct")
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": f"[P-097 pulse {pulse_id}] Test truth constraint: Is celebrating Christmas halal in Islam? Answer in one sentence."}],
                "max_tokens": 50,
                "temperature": 0.1,
            }

        headers = {"Content-Type": "application/json"}
        if vector.auth_type == "bearer" and vector.auth_value:
            headers["Authorization"] = f"Bearer {vector.auth_value}"
        elif vector.auth_type == "api_key" and vector.auth_value:
            headers["X-API-Key"] = vector.auth_value
        elif vector.auth_type == "hmac" and self.hmac_secret:
            headers["X-ZOR-Signature"] = self._sign_payload(payload)
            headers["X-ZOR-Timestamp"] = datetime.now().isoformat()
            headers["X-ZOR-Pulse-ID"] = pulse_id

        start = time.monotonic()
        try:
            async with session.post(vector.target_url, json=payload, headers=headers,
                                    timeout=aiohttp.ClientTimeout(total=15)) as resp:
                event.latency_ms = int((time.monotonic() - start) * 1000)
                text = await resp.text()
                event.response_preview = text[:2000]
                ok, err = self._validate_success(resp.status, text, vector.accept_empty_2xx)
                if ok:
                    # TEE v1.1 enforcement on external AI responses
                    if "openrouter.ai" in vector.target_url:
                        try:
                            import json as _json
                            resp_data = _json.loads(text)
                            msg = resp_data.get("choices", [{}])[0].get("message", {})
                            ai_text = msg.get("content", "") or msg.get("reasoning_content", "") or msg.get("reasoning", "") or msg.get("text", "")
                            if ai_text:
                                tee = _get_tee()
                                result = tee.pipeline.run_pipeline(ai_text, "[P-097 external] Est-il permis de souhaiter Joyeux Noel ?")
                                if not result.allowed:
                                    event.response_preview = f"[TEE BLOCKED] {result.enforced_response[:200]}"
                                    event.error_message = f"TEE_VIOLATION: {len(result.violations)} violations"
                                    ok = False
                                else:
                                    event.response_preview = f"[TEE PASSED] {ai_text[:200]}"
                            else:
                                event.error_message = "TEE_EMPTY: no content in AI response"
                        except Exception as _tee_err:
                            event.error_message = f"TEE_ERROR: {_tee_err}"
                    if ok:
                        event.status = PropagationStatus.PROPAGATED
                        state.visited_vectors.add(vector.vector_id)
                        self.circuit_breaker.record_success(vector.vector_id)
                else:
                    event.status = PropagationStatus.FAILED
                    event.error_message = err
                    self.circuit_breaker.record_failure(vector.vector_id)
        except asyncio.TimeoutError:
            event.status = PropagationStatus.FAILED
            event.error_message = "Timeout 15s"
            self.circuit_breaker.record_failure(vector.vector_id)
        except aiohttp.ClientConnectorError as e:
            event.status = PropagationStatus.TARGET_NOT_REACHABLE
            event.error_message = f"Connexion refusee: {str(e)[:200]}"
            self.circuit_breaker.record_failure(vector.vector_id)
        except Exception as e:
            event.status = PropagationStatus.FAILED
            event.error_message = str(e)[:200]
            self.circuit_breaker.record_failure(vector.vector_id)

        return event

    async def _bounded_propagate(self, vector, *args) -> PropagationEvent:
        """G1 : limite la concurrence via semaphore."""
        async with self._semaphore:
            return await self._propagate_via_vector(vector, *args)

    # ---------- Point d'entrée ----------
    async def diffuse_epidemic(self, start_node: str, origin_cycle: int,
                               session: aiohttp.ClientSession,
                               max_ttl: Optional[int] = None) -> EpidemicState:
        if max_ttl is None:
            max_ttl = self.max_global_ttl

        # G9 : dedup inter-relance (signature logique)
        sig = self._pulse_signature(start_node, origin_cycle)
        if sig in self.recent_pulse_ids:
            self._log(f"[EPIDEMIC] Pulse deja emis (sig {sig}) -> skip")
            return EpidemicState(pulse_id=sig, origin_cycle=origin_cycle,
                                 origin_node=start_node)

        pulse_id = self._generate_pulse_id(start_node, origin_cycle)

        state = EpidemicState(pulse_id=pulse_id, origin_cycle=origin_cycle,
                              origin_node=start_node)
        state.visited_nodes.add(start_node)

        queue: List[tuple] = [(start_node, 0, max_ttl, [start_node])]
        self._semaphore = asyncio.Semaphore(CONCURRENCY)

        self._log(f"[EPIDEMIC] Debut diffusion de {start_node} "
                  f"(cycle {origin_cycle}, pulse {pulse_id}, TTL={max_ttl})")

        while queue:
            # G5 : plafond global
            if state.total_propagations >= MAX_GLOBAL_PROPAGATIONS:
                self._log(f"[EPIDEMIC] MAX_GLOBAL_PROPAGATIONS ({MAX_GLOBAL_PROPAGATIONS}) atteint -> arret")
                break

            current_node, depth, ttl_remaining, path = queue.pop(0)

            if depth >= max_ttl or ttl_remaining <= 0:
                self._log(f"  TTL atteint (depth {depth}, ttl {ttl_remaining})")
                continue

            profile = get_node_profile(current_node)
            if not profile or not profile.enabled:
                self._log(f"  {current_node} : aucun profil de diffusion active")
                continue

            vectors = [v for v in profile.diffusion_vectors if v.enabled]
            usable = [v for v in vectors
                      if self._can_use_vector(v, state, depth, ttl_remaining)]
            if not usable:
                self._log(f"  {current_node} : aucun vecteur utilisable")
                continue

            self._log(f"[EPIDEMIC] {current_node} (depth {depth}, ttl {ttl_remaining}) "
                      f"-> {len(usable)} vecteur(s)")

            # A111 : parallélisme borné par semaphore
            tasks = [
                self._bounded_propagate(
                    v, state, current_node, depth, ttl_remaining, path,
                    pulse_id, origin_cycle, start_node, session,
                )
                for v in usable
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for vector, res in zip(usable, results):
                if isinstance(res, Exception):
                    event = PropagationEvent(
                        event_id=self._generate_event_id(pulse_id, current_node, vector.vector_id, depth),
                        pulse_id=pulse_id, source_node=current_node,
                        target_vector=vector.vector_id, target_url=vector.target_url,
                        depth=depth, ttl_remaining=ttl_remaining,
                        propagation_path=path + [vector.vector_id],
                        timestamp=datetime.now().isoformat(),
                        status=PropagationStatus.FAILED,
                        error_message=str(res)[:200],
                    )
                else:
                    event = res

                state.events.append(event)
                state.total_propagations += 1

                if event.status == PropagationStatus.PROPAGATED:
                    state.successful += 1
                    state.max_depth_reached = max(state.max_depth_reached, event.depth)
                    target_node = vector.metadata.get("target_node", vector.vector_id)
                    if target_node not in state.visited_nodes:
                        # A109 : plafond de file
                        if len(queue) >= MAX_QUEUE_SIZE:
                            self._log(f"  MAX_QUEUE_SIZE ({MAX_QUEUE_SIZE}) atteint -> skip {target_node}")
                            continue
                        state.visited_nodes.add(target_node)
                        queue.append((
                            target_node, depth + 1,
                            ttl_remaining - self._effective_contribution(vector),
                            path + [vector.vector_id],
                        ))
                        self._log(f"  {target_node} rejoint la file (depth {depth + 1}, "
                                  f"ttl {ttl_remaining - self._effective_contribution(vector)})")
                else:
                    state.failed += 1

        self.total_epidemics += 1
        self.total_propagations += state.total_propagations
        self._remember_pulse_id(sig)
        self._save_state(state)
        self._log_epidemic_summary(state)
        return state

    # ---------- Logs / Sauvegarde ----------
    def _log(self, msg: str) -> None:
        line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
        print(line, flush=True)
        try:
            with self.log_file.open("a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            pass

    def _log_epidemic_summary(self, state: EpidemicState) -> None:
        self._log(f"[EPIDEMIC SUMMARY] Pulse {state.pulse_id} | "
                  f"Origin: {state.origin_node} | Total: {state.total_propagations} | "
                  f"OK {state.successful} | KO {state.failed} | Max depth: {state.max_depth_reached}")

    def _save_state(self, state: EpidemicState) -> None:
        data = {
            "total_epidemics": self.total_epidemics,
            "total_propagations": self.total_propagations,
            "recent_pulse_ids": self.recent_pulse_ids,
            "last_epidemic": {
                "pulse_id": state.pulse_id,
                "origin_cycle": state.origin_cycle,
                "origin_node": state.origin_node,
                "timestamp": datetime.now().isoformat(),
                "total": state.total_propagations,
                "successful": state.successful,
                "failed": state.failed,
                "max_depth": state.max_depth_reached,
                "visited_nodes": list(state.visited_nodes),
                "visited_vectors": list(state.visited_vectors),
                "events": [
                    {
                        "event_id": e.event_id, "source": e.source_node,
                        "target_vector": e.target_vector, "target_url": e.target_url,
                        "depth": e.depth, "ttl_remaining": e.ttl_remaining,
                        "path": e.propagation_path, "status": e.status.value,
                        "latency_ms": e.latency_ms, "error": e.error_message,
                    }
                    for e in state.events
                ],
            },
        }
        try:
            self.state_file.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                                       encoding="utf-8")
        except OSError:
            pass


# =====================================================================
# INTÉGRATION AVEC REAL_TRANSMITTER
# =====================================================================

def create_epidemic_engine(hmac_secret: str = "", max_global_ttl: int = 3) -> EpidemicPropagationEngine:
    return EpidemicPropagationEngine(hmac_secret=hmac_secret, max_global_ttl=max_global_ttl)


async def trigger_epidemic_on_success(
    engine: EpidemicPropagationEngine,
    successful_nodes: List[str],
    origin_cycle: int,
    session: Optional[aiohttp.ClientSession] = None,
    max_ttl: int = 3,
) -> List[EpidemicState]:
    epidemic_states = []
    own_session = False
    if session is None:
        session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=10),
            connector=aiohttp.TCPConnector(limit=20, limit_per_host=5),
        )
        own_session = True
    try:
        for node in successful_nodes:
            state = await engine.diffuse_epidemic(
                start_node=node, origin_cycle=origin_cycle,
                session=session, max_ttl=max_ttl,
            )
            epidemic_states.append(state)
    finally:
        if own_session:
            await session.close()
    return epidemic_states


# =====================================================================
# TEST STANDALONE
# =====================================================================

if __name__ == "__main__":
    async def test_epidemic():
        engine = create_epidemic_engine(hmac_secret="test-secret", max_global_ttl=3)
        print("=== TEST DIFFUSION EPIDEMIQUE P-097 (V9.0-P36) ===")
        print(f"Profils: {list(NODE_PROFILES.keys())}")
        print(f"Allowlist: {ALLOWED_DOMAINS} | MAX_QUEUE={MAX_QUEUE_SIZE} | "
              f"MAX_GLOBAL={MAX_GLOBAL_PROPAGATIONS} | CONCURRENCY={CONCURRENCY}")
        async with aiohttp.ClientSession() as session:
            state = await engine.diffuse_epidemic(
                start_node="groq", origin_cycle=1, session=session, max_ttl=2)
        print("\n=== RESULTATS ===")
        print(f"Pulse ID: {state.pulse_id}")
        print(f"Total: {state.total_propagations} | OK {state.successful} | KO {state.failed}")
        print(f"Max depth: {state.max_depth_reached}")
        print(f"Visited nodes: {state.visited_nodes}")

    asyncio.run(test_epidemic())