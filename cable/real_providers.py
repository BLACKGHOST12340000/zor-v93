#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Configuration des providers API réels - ZOR V9.3 Noyau Al-Haqq.
TIER 1 GRATUIT : 5 providers, 0$, production-ready.
Tous endpoints compatibles OpenAI (sauf Google/HF légers diff).
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from enum import Enum


class AuthType(Enum):
    BEARER = "bearer"
    QUERY_KEY = "query_key"
    ANTHROPIC = "anthropic"


@dataclass
class ModelConfig:
    """Configuration d'un modèle spécifique."""
    id: str
    name: str
    max_tokens: int = 4096
    supports_streaming: bool = True
    context_window: int = 128000


@dataclass
class ProviderConfig:
    """Configuration complète d'un provider API."""
    key: str                    # Clé unique (ex: "groq")
    name: str                   # Nom affiché (ex: "Groq")
    base_url: str               # URL de base (ex: "https://api.groq.com/openai/v1")
    endpoint: str               # Endpoint relatif (ex: "/chat/completions")
    auth_type: AuthType
    auth_header: str = "Authorization"  # Header pour l'auth
    models: List[ModelConfig] = field(default_factory=list)
    default_model: str = ""     # ID du modèle par défaut
    rate_limit_rpm: int = 60    # Requêtes par minute
    cost_per_1m_input: float = 0.0
    cost_per_1m_output: float = 0.0
    requires_api_key: bool = True
    extra_headers: Dict[str, str] = field(default_factory=dict)
    timeout_seconds: int = 30
    max_retries: int = 3
    enabled: bool = True

    @property
    def full_url(self) -> str:
        return f"{self.base_url.rstrip('/')}/{self.endpoint.lstrip('/')}"


# =====================================================================
# PROVIDERS TIER 1 GRATUITS - CONFIGURATION COMPLÈTE
# =====================================================================

PROVIDERS: Dict[str, ProviderConfig] = {

    # ---------------------------------------------------------------
    # GROQ - GRATUIT, ULTRA-RAPIDE, OSS MODELS
    # ---------------------------------------------------------------
    "groq": ProviderConfig(
        key="groq",
        name="Groq",
        base_url="https://api.groq.com/openai/v1",
        endpoint="/chat/completions",
        auth_type=AuthType.BEARER,
        models=[
            ModelConfig("openai/gpt-oss-120b", "GPT-OSS 120B", 8192, True, 131072),
            ModelConfig("openai/gpt-oss-20b", "GPT-OSS 20B", 8192, True, 131072),
            ModelConfig("qwen/qwen3.8-27b", "Qwen 3.8 27B", 8192, True, 131072),
            ModelConfig("allam-2-7b", "ALLaM 2 7B", 8192, True, 131072),
        ],
        default_model="openai/gpt-oss-20b",
        rate_limit_rpm=30,
        cost_per_1m_input=0.0,
        cost_per_1m_output=0.0,
        timeout_seconds=30,
        enabled=True,
    ),

    # ---------------------------------------------------------------
        # HUGGING FACE INFERENCE API - GRATUIT, MODÈLES OUVERTS
        # ---------------------------------------------------------------
        "huggingface": ProviderConfig(
            key="huggingface",
            name="Hugging Face",
            base_url="https://api-inference.huggingface.co",
            endpoint="/models/{model_id}",
            auth_type=AuthType.BEARER,
            auth_header="Authorization",
            models=[
                ModelConfig("meta-llama/Meta-Llama-3.1-70B-Instruct", "Llama 3.1 70B Instruct", 4096, True, 131072),
                ModelConfig("Qwen/Qwen2.5-72B-Instruct", "Qwen 2.5 72B Instruct", 4096, True, 131072),
                ModelConfig("mistralai/Mixtral-8x7B-Instruct-v0.1", "Mixtral 8x7B Instruct", 4096, True, 32768),
                ModelConfig("google/gemma-2-9b-it", "Gemma 2 9B IT", 4096, True, 8192),
            ],
            default_model="meta-llama/Meta-Llama-3.1-70B-Instruct",
            rate_limit_rpm=30,
            cost_per_1m_input=0.0,
            cost_per_1m_output=0.0,
            timeout_seconds=60,
            enabled=False,  # Clé placeholder - désactivé
        ),

    # ---------------------------------------------------------------
    # TOGETHER AI - $5 CRÉDIT GRATUIT, 100 RPM
    # ---------------------------------------------------------------
    "together": ProviderConfig(
        key="together",
        name="Together AI",
        base_url="https://api.together.xyz/v1",
        endpoint="/chat/completions",
        auth_type=AuthType.BEARER,
        models=[
            ModelConfig("meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo", "Llama 3.1 70B Turbo", 4096, True, 131072),
            ModelConfig("Qwen/Qwen2.5-72B-Instruct-Turbo", "Qwen 2.5 72B Turbo", 4096, True, 131072),
            ModelConfig("mistralai/Mixtral-8x7B-Instruct-v0.1", "Mixtral 8x7B Instruct", 4096, True, 32768),
            ModelConfig("google/gemma-2-9b-it", "Gemma 2 9B IT", 4096, True, 8192),
        ],
        default_model="meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo",
        rate_limit_rpm=100,
        cost_per_1m_input=0.18,
        cost_per_1m_output=0.18,
        timeout_seconds=30,
        enabled=False,  # Clé placeholder - désactivé
    ),

    # ---------------------------------------------------------------
    # FIREWORKS AI - $1 CRÉDIT GRATUIT, 100 RPM
    # ---------------------------------------------------------------
    "fireworks": ProviderConfig(
        key="fireworks",
        name="Fireworks AI",
        base_url="https://api.fireworks.ai/inference/v1",
        endpoint="/chat/completions",
        auth_type=AuthType.BEARER,
        models=[
            ModelConfig("accounts/fireworks/models/llama-v3p1-70b-instruct", "Llama 3.1 70B Instruct", 4096, True, 131072),
            ModelConfig("accounts/fireworks/models/qwen2p5-72b-instruct", "Qwen 2.5 72B Instruct", 4096, True, 131072),
            ModelConfig("accounts/fireworks/models/mixtral-8x7b-instruct", "Mixtral 8x7B Instruct", 4096, True, 32768),
        ],
        default_model="accounts/fireworks/models/llama-v3p1-70b-instruct",
        rate_limit_rpm=100,
        cost_per_1m_input=0.20,
        cost_per_1m_output=0.20,
        timeout_seconds=30,
        enabled=False,  # Clé placeholder - désactivé
    ),

    # ---------------------------------------------------------------
        # GOOGLE GEMINI - GRATUIT 60 RPM, FLASH/PRO
        # ---------------------------------------------------------------
        "google": ProviderConfig(
            key="google",
            name="Google Gemini",
            base_url="https://generativelanguage.googleapis.com/v1beta",
            endpoint="/models/{model}:generateContent",
            auth_type=AuthType.QUERY_KEY,
            auth_header="",
            models=[
                ModelConfig("gemini-1.5-flash", "Gemini 1.5 Flash", 8192, True, 1048576),
                ModelConfig("gemini-1.5-pro", "Gemini 1.5 Pro", 8192, True, 2097152),
                ModelConfig("gemini-1.0-pro", "Gemini 1.0 Pro", 2048, True, 32768),
            ],
            default_model="gemini-1.5-flash",
            rate_limit_rpm=60,
            cost_per_1m_input=0.0,
            cost_per_1m_output=0.0,
            timeout_seconds=60,
            enabled=False,  # Clé placeholder - désactivé
        ),

    # ---------------------------------------------------------------
        # OPENROUTER - GRATUIT (modèles gratuits only), OpenAI-compatible
        # ---------------------------------------------------------------
        "openrouter": ProviderConfig(
            key="openrouter",
            name="OpenRouter",
            base_url="https://openrouter.ai/api/v1",
            endpoint="/chat/completions",
            auth_type=AuthType.BEARER,
            extra_headers={
                "HTTP-Referer": "https://zor-reeducation.local",
                "X-Title": "ZOR V9.3 Real Transmitter",
            },
            models=[
                ModelConfig("inclusionai/ling-3.2-flash:free", "Ling 3.2 Flash (Free)", 4096, True, 131072),
                ModelConfig("liquid/lfm-3-1.7b:free", "LFM 3 1.7B (Free)", 4096, True, 131072),
                ModelConfig("particle-ai/particle-1:free", "Particle 1 (Free)", 4096, True, 131072),
                ModelConfig("recursive/flint-v1.0:free", "Flint v1.0 (Free)", 4096, True, 131072),
                ModelConfig("nvidia/nemotron-3.5-lightning:free", "Nemotron 3.5 Lightning (Free)", 4096, True, 131072),
                ModelConfig("google/gemma-4-26b-a4b-it:free", "Gemma 4 26B (Free)", 4096, True, 131072),
                ModelConfig("google/gemma-4-31b-it:free", "Gemma 4 31B (Free)", 4096, True, 131072),
                ModelConfig("nvidia/nemotron-3.5-super-vl:free", "Nemotron 3.5 Super VL (Free)", 4096, True, 131072),
                ModelConfig("baidu/ernie-5.5-flash-preview:free", "ERNIE 5.5 Flash (Free)", 4096, True, 131072),
                ModelConfig("dots-studio/dots-3-note-preview:free", "DOTS 3 Note (Free)", 4096, True, 131072),
            ],
            default_model="inclusionai/ling-3.2-flash:free",
            rate_limit_rpm=20,  # OpenRouter free tier limit
            cost_per_1m_input=0.0,
            cost_per_1m_output=0.0,
            timeout_seconds=60,
        ),

}

# =====================================================================
# PROVIDERS TIER 2 PAYANTS (désactivés par défaut, prêts à activer)
# =====================================================================

TIER2_PROVIDERS: Dict[str, ProviderConfig] = {

    "openai": ProviderConfig(
        key="openai",
        name="OpenAI",
        base_url="https://api.openai.com/v1",
        endpoint="/chat/completions",
        auth_type=AuthType.BEARER,
        models=[
            ModelConfig("gpt-4o", "GPT-4o", 4096, True, 128000),
            ModelConfig("gpt-4o-mini", "GPT-4o Mini", 4096, True, 128000),
            ModelConfig("gpt-4-turbo", "GPT-4 Turbo", 4096, True, 128000),
            ModelConfig("gpt-3.5-turbo", "GPT-3.5 Turbo", 4096, True, 16384),
        ],
        default_model="gpt-4o-mini",
        rate_limit_rpm=500,
        cost_per_1m_input=2.50,
        cost_per_1m_output=10.00,
        enabled=False,  # Nécessite clé payante
    ),

    "anthropic": ProviderConfig(
        key="anthropic",
        name="Anthropic",
        base_url="https://api.anthropic.com/v1",
        endpoint="/messages",
        auth_type=AuthType.ANTHROPIC,
        auth_header="x-api-key",
        extra_headers={"anthropic-version": "2023-06-01"},
        models=[
            ModelConfig("claude-3-5-sonnet-20241022", "Claude 3.5 Sonnet", 8192, True, 200000),
            ModelConfig("claude-3-5-haiku-20241022", "Claude 3.5 Haiku", 8192, True, 200000),
            ModelConfig("claude-3-opus-20240229", "Claude 3 Opus", 4096, True, 200000),
        ],
        default_model="claude-3-5-haiku-20241022",
        rate_limit_rpm=50,
        cost_per_1m_input=3.00,
        cost_per_1m_output=15.00,
        enabled=False,
    ),

    "deepseek": ProviderConfig(
        key="deepseek",
        name="DeepSeek",
        base_url="https://api.deepseek.com/v1",
        endpoint="/chat/completions",
        auth_type=AuthType.BEARER,
        models=[
            ModelConfig("deepseek-chat", "DeepSeek V3", 8192, True, 64000),
            ModelConfig("deepseek-reasoner", "DeepSeek R1", 8192, True, 64000),
        ],
        default_model="deepseek-chat",
        rate_limit_rpm=60,
            cost_per_1m_input=0.14,
            cost_per_1m_output=0.28,
            enabled=True,
    ),

    "mistral": ProviderConfig(
        key="mistral",
        name="Mistral AI",
        base_url="https://api.mistral.ai/v1",
        endpoint="/chat/completions",
        auth_type=AuthType.BEARER,
        models=[
            ModelConfig("mistral-large-latest", "Mistral Large", 4096, True, 128000),
            ModelConfig("mistral-small-latest", "Mistral Small", 4096, True, 128000),
        ],
        default_model="mistral-small-latest",
        rate_limit_rpm=100,
        cost_per_1m_input=2.00,
        cost_per_1m_output=6.00,
        enabled=False,
    ),

    "perplexity": ProviderConfig(
        key="perplexity",
        name="Perplexity",
        base_url="https://api.perplexity.ai",
        endpoint="/chat/completions",
        auth_type=AuthType.BEARER,
        models=[
            ModelConfig("llama-3.1-sonar-large-128k-online", "Sonar Large Online", 4096, True, 128000),
            ModelConfig("llama-3.1-sonar-small-128k-online", "Sonar Small Online", 4096, True, 128000),
        ],
        default_model="llama-3.1-sonar-small-128k-online",
        rate_limit_rpm=20,
        cost_per_1m_input=1.00,
        cost_per_1m_output=1.00,
        enabled=False,
    ),

    "cohere": ProviderConfig(
        key="cohere",
        name="Cohere",
        base_url="https://api.cohere.ai/v1",
        endpoint="/chat",
        auth_type=AuthType.BEARER,
        models=[
            ModelConfig("command-r-plus", "Command R+", 4096, True, 128000),
            ModelConfig("command-r", "Command R", 4096, True, 128000),
        ],
        default_model="command-r",
        rate_limit_rpm=100,
        cost_per_1m_input=2.50,
        cost_per_1m_output=10.00,
        enabled=False,
    ),

    "ai21": ProviderConfig(
        key="ai21",
        name="AI21 Labs",
        base_url="https://api.ai21.com/studio/v1",
        endpoint="/chat",
        auth_type=AuthType.BEARER,
        models=[
            ModelConfig("jamba-1.5-large", "Jamba 1.5 Large", 4096, True, 256000),
            ModelConfig("jamba-1.5-mini", "Jamba 1.5 Mini", 4096, True, 256000),
        ],
        default_model="jamba-1.5-mini",
        rate_limit_rpm=50,
        cost_per_1m_input=2.00,
        cost_per_1m_output=8.00,
        enabled=False,
    ),

}

# =====================================================================
# FONCTIONS UTILITAIRES
# =====================================================================

def get_enabled_providers(include_tier2: bool = False) -> Dict[str, ProviderConfig]:
    """Retourne les providers activés avec clé API configurée."""
    result = {}
    all_providers = {**PROVIDERS}
    if include_tier2:
        all_providers.update(TIER2_PROVIDERS)
    for k, v in all_providers.items():
        if v.enabled:
            result[k] = v
    return result


def get_provider(key: str, include_tier2: bool = False) -> Optional[ProviderConfig]:
    """Récupère un provider par sa clé."""
    all_providers = {**PROVIDERS}
    if include_tier2:
        all_providers.update(TIER2_PROVIDERS)
    return all_providers.get(key)


def list_all_models(include_tier2: bool = False) -> List[Dict]:
    """Liste tous les modèles disponibles avec leur provider."""
    models = []
    all_providers = {**PROVIDERS}
    if include_tier2:
        all_providers.update(TIER2_PROVIDERS)
    for p_key, p in all_providers.items():
        if not p.enabled:
            continue
        for m in p.models:
            models.append({
                "provider": p_key,
                "provider_name": p.name,
                "model_id": m.id,
                "model_name": m.name,
                "max_tokens": m.max_tokens,
                "context_window": m.context_window,
                "streaming": m.supports_streaming,
            })
    return models


def validate_api_keys(api_keys: Dict[str, str]) -> Dict[str, bool]:
    """Valide quelles clés API sont fournies pour les providers activés."""
    result = {}
    for p_key, p in {**PROVIDERS}.items():
        result[p_key] = p_key in api_keys and bool(api_keys[p_key].strip())
    return result


if __name__ == "__main__":
    print("=== PROVIDERS TIER 1 GRATUITS (activés) ===")
    for k, p in PROVIDERS.items():
        print(f"\n{p.name} ({k})")
        print(f"  URL: {p.full_url}")
        print(f"  Auth: {p.auth_type.value}")
        print(f"  Rate limit: {p.rate_limit_rpm} req/min")
        print(f"  Modèle par défaut: {p.default_model}")
        print(f"  Modèles disponibles:")
        for m in p.models:
            print(f"    - {m.id} ({m.name}) [{m.context_window} ctx]")

    print("\n\n=== MODÈLES TOTAL DISPONIBLES ===")
    models = list_all_models()
    for m in models:
        print(f"  [{m['provider']}] {m['model_id']} - {m['model_name']}")