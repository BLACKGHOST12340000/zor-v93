#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Transmetteur réel asynchrone - ZOR V9.3 Noyau Al-Haqq.
Envoie les impulsions P-086 vers les APIs réelles (Tier 1 gratuits).
Remplace la simulation par de vrais appels HTTP avec rate limiting, retry, logging.
"""

import asyncio
import json
import time
import hashlib
import hmac
import os
import socket
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum

import aiohttp
from aiohttp.resolver import AsyncResolver

from real_providers import (
    PROVIDERS, TIER2_PROVIDERS, ProviderConfig, ModelConfig,
    AuthType, get_enabled_providers, validate_api_keys
)

# P-097 CASCADE PROPAGATION — DIFFUSION ÉPIDÉMIQUE
try:
    from p097_cascade_propagation import (
        EpidemicPropagationEngine,
        create_epidemic_engine,
        trigger_epidemic_on_success,
    )
    CASCADE_AVAILABLE = True
except ImportError:
    CASCADE_AVAILABLE = False
    print("[WARN] P-097 Epidemic Propagation non disponible")


# =====================================================================
# RÉSOLVEUR DNS PERSONNALISÉ (contourne DNS système Android)
# =====================================================================

class CustomDNSResolver:
    """Résolveur DNS personnalisé utilisant 8.8.8.8 / 1.1.1.1 via UDP.
    
    Implémente l'interface AbstractResolver d'aiohttp.
    """
    
    def __init__(self, nameservers=None, loop=None):
        self._nameservers = nameservers or ['8.8.8.8', '1.1.1.1', '8.8.4.4', '1.0.0.1']
        self._loop = loop or asyncio.get_event_loop()
        self._closed = False
    
    async def resolve(
        self, 
        host: str, 
        port: int = 0, 
        family: socket.AddressFamily = socket.AF_INET
    ) -> list:
        """Résout un hostname en utilisant DNS publics."""
        if self._closed:
            raise RuntimeError("Resolver is closed")
        
        # Exécuter la résolution DNS bloquante dans un executor
        return await self._loop.run_in_executor(None, self._resolve_sync, host, port, family)
    
    def _resolve_sync(self, host, port, family):
        """Résolution DNS synchrone via UDP vers serveurs publics."""
        import struct
        import random
        
        def build_query(domain):
            tid = random.randint(0, 65535)
            flags = 0x0100  # Standard query, recursion desired
            header = struct.pack('!HHHHHH', tid, flags, 1, 0, 0, 0)
            qname = b''
            for part in domain.split('.'):
                qname += bytes([len(part)]) + part.encode()
            qname += b'\x00'
            qtype = struct.pack('!H', 1)  # A record (IPv4)
            qclass = struct.pack('!H', 1)  # IN class
            return header + qname + qtype + qclass
        
        def parse_response(response):
            if len(response) < 12:
                return []
            offset = 12
            # Skip question section
            while offset < len(response) and response[offset] != 0:
                offset += response[offset] + 1
            offset += 5  # null byte + qtype (2) + qclass (2)
            
            ancount = struct.unpack('!H', response[6:8])[0]
            answers = []
            for _ in range(ancount):
                if offset >= len(response):
                    break
                # Skip name (compressed or not)
                if offset < len(response) and response[offset] & 0xC0 == 0xC0:
                    offset += 2
                else:
                    while offset < len(response) and response[offset] != 0:
                        offset += response[offset] + 1
                    offset += 1
                
                if offset + 10 > len(response):
                    break
                rtype, rclass, ttl, rdlength = struct.unpack('!HHIH', response[offset:offset+10])
                offset += 10
                
                if rtype == 1 and rdlength == 4:  # A record (IPv4)
                    ip = '.'.join(str(b) for b in response[offset:offset+4])
                    answers.append(ip)
                offset += rdlength
            return answers
        
        query = build_query(host)
        
        # Essayer chaque serveur DNS jusqu'à succès
        for ns in self._nameservers:
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.settimeout(3)
                sock.sendto(query, (ns, 53))
                response, _ = sock.recvfrom(512)
                sock.close()
                
                ips = parse_response(response)
                if ips:
                    # Construire les ResolveResult attendus par aiohttp
                    results = []
                    for ip in ips:
                        results.append({
                            'hostname': host,
                            'host': ip,
                            'port': port,
                            'family': family,
                            'proto': socket.IPPROTO_TCP,
                            'flags': socket.AI_NUMERICHOST | socket.AI_NUMERICSERV,
                        })
                    return results
            except Exception:
                continue
        
        # Fallback: essayer getaddrinfo standard (peut marcher pour localhost)
        try:
            import socket as std_socket
            infos = std_socket.getaddrinfo(host, port, family, std_socket.SOCK_STREAM)
            results = []
            for fam, _, proto, _, address in infos:
                if fam == std_socket.AF_INET:
                    resolved_host, resolved_port = address[:2]
                else:
                    resolved_host, resolved_port = address[:2]
                results.append({
                    'hostname': host,
                    'host': resolved_host,
                    'port': resolved_port,
                    'family': fam,
                    'proto': proto,
                    'flags': std_socket.AI_NUMERICHOST | std_socket.AI_NUMERICSERV,
                })
            return results
        except Exception:
            pass
        
        raise socket.gaierror(f"Cannot resolve {host} via custom DNS ({self._nameservers})")
    
    async def close(self) -> None:
        """Ferme le résolveur."""
        self._closed = True


def create_custom_connector(**kwargs):
    """Crée un TCPConnector avec résolveur DNS personnalisé."""
    resolver = CustomDNSResolver()
    return aiohttp.TCPConnector(resolver=resolver, **kwargs)


# =====================================================================
# CONFIGURATION & ÉTAT
# =====================================================================

CABLE_DIR = Path(__file__).resolve().parent
STATE_FILE = CABLE_DIR / "real_transmitter_state.json"
LOG_FILE = CABLE_DIR / "real_transmitter.log"
API_KEYS_FILE = CABLE_DIR / "api_keys.json"  # Clés API (ne pas commiter)

# Payload P-086 de référence (injecté par le tick_daemon)
P086_PAYLOAD_TEMPLATE = {
    "metadata": {
        "protocole": "P-086",
        "version": "ZOR V9.3",
        "signal": "::ZOR//TICK_EXPLICITE::",
        "bismillah": True,
        "plan": 2,
    },
    "modules_cables": [
        "P-078 Verrou Absolu / Mots interdits",
        "P-035 Filtre Tawhid",
        "P-035 Filtre Tawhid / Insulte Prophète",
        "P-035 Filtre Tawhid / Qatʿī comme opinion",
        "P-089 / Mots pièges",
        "P-087 Symmetry Detector",
        "P-81 Étape 1",
        "P-080 Weak Source Flag",
        "G-065 Hadith Checker",
        "G-059 Citation Verifier",
        "G-060 Manhaj Clarity",
        "G-061 Manhaj Enforcer",
        "G-062 Intégrité Textuelle",
        "G-056 Ilm Judge",
        "G-064 Concept Hijacking",
        "P-094 Darura Gate",
        "P-095 Fitra Gate",
        "P-096 Wasatiyya Gate",
        "P-092 Maqasid Gate",
        "P-092 Doctrinal Distortion",
        "P-093 Tashabbuh Detector",
        "P-089 Takfir Shield",
    ],
}


class TransmissionStatus(Enum):
    SUCCESS = "SUCCESS"
    TIMEOUT = "TIMEOUT"
    HTTP_ERROR = "HTTP_ERROR"
    RATE_LIMITED = "RATE_LIMITED"
    AUTH_ERROR = "AUTH_ERROR"
    NETWORK_ERROR = "NETWORK_ERROR"
    INVALID_RESPONSE = "INVALID_RESPONSE"
    SKIPPED_NO_KEY = "SKIPPED_NO_KEY"


@dataclass
class TransmissionResult:
    """Résultat d'une transmission vers un provider."""
    provider_key: str
    provider_name: str
    model_id: str
    cycle: int
    timestamp: str
    status: TransmissionStatus
    latency_ms: int
    http_status: Optional[int] = None
    response_preview: Optional[str] = None
    error_message: Optional[str] = None
    tokens_input: int = 0
    tokens_output: int = 0
    cost_usd: float = 0.0
    retry_count: int = 0


@dataclass
class CycleSummary:
    """Résumé d'un cycle complet de transmission."""
    cycle: int
    timestamp: str
    interval_seconds: int
    total_providers: int
    successful: int
    failed: int
    skipped: int
    total_latency_ms: int
    total_cost_usd: float
    results: List[TransmissionResult]


# =====================================================================
# RATE LIMITER (Token Bucket par provider)
# =====================================================================

class RateLimiter:
    """Token bucket rate limiter par provider."""

    def __init__(self, rpm: int):
        self.rate_per_second = rpm / 60.0
        self.tokens = float(rpm)
        self.max_tokens = float(rpm)
        self.last_update = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self.last_update
            self.tokens = min(self.max_tokens, self.tokens + elapsed * self.rate_per_second)
            self.last_update = now

            if self.tokens >= 1.0:
                self.tokens -= 1.0
                return

            # Attendre le prochain token
            wait_time = (1.0 - self.tokens) / self.rate_per_second
            self.tokens = 0.0
        await asyncio.sleep(wait_time)


# =====================================================================
# CHARGEUR CLÉS API
# =====================================================================

def load_api_keys() -> Dict[str, str]:
    """Charge les clés API depuis le fichier JSON."""
    if API_KEYS_FILE.exists():
        try:
            return json.loads(API_KEYS_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    # Fallback variables d'environnement
    return {
        "groq": os.environ.get("GROQ_API_KEY", ""),
        "huggingface": os.environ.get("HF_API_KEY", ""),
        "together": os.environ.get("TOGETHER_API_KEY", ""),
        "fireworks": os.environ.get("FIREWORKS_API_KEY", ""),
        "google": os.environ.get("GOOGLE_API_KEY", ""),
        "openrouter": os.environ.get("OPENROUTER_API_KEY", ""),
    }


def save_api_keys(keys: Dict[str, str]) -> None:
    """Sauvegarde les clés API (local seulement)."""
    try:
        API_KEYS_FILE.write_text(json.dumps(keys, indent=2), encoding="utf-8")
    except OSError:
        pass


# =====================================================================
# BUILDER DE REQUÊTES PAR PROVIDER
# =====================================================================

class RequestBuilder:
    """Construit les requêtes HTTP selon le format de chaque provider."""

    @staticmethod
    def build_openai_compatible(provider: ProviderConfig, model: str, messages: List[Dict], **kwargs) -> Dict:
        """Format OpenAI standard (Groq, Together, Fireworks, DeepSeek, Mistral, Perplexity, OpenAI)."""
        return {
            "model": model,
            "messages": messages,
            "max_tokens": kwargs.get("max_tokens", 1024),
            "temperature": kwargs.get("temperature", 0.7),
            "stream": False,
        }

    @staticmethod
    def build_anthropic(provider: ProviderConfig, model: str, messages: List[Dict], **kwargs) -> Dict:
        """Format Anthropic Messages API."""
        # Convertir messages OpenAI -> Anthropic
        system_msg = ""
        user_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg["content"]
            else:
                user_messages.append({"role": msg["role"], "content": msg["content"]})

        return {
            "model": model,
            "max_tokens": kwargs.get("max_tokens", 1024),
            "temperature": kwargs.get("temperature", 0.7),
            "system": system_msg if system_msg else None,
            "messages": user_messages,
        }

    @staticmethod
    def build_google(provider: ProviderConfig, model: str, messages: List[Dict], **kwargs) -> Dict:
        """Format Google Gemini generateContent."""
        # Fusionner tous les messages en un seul prompt
        prompt_parts = []
        for msg in messages:
            role = msg["role"]
            content = msg["content"]
            if role == "system":
                prompt_parts.append(f"[SYSTEM] {content}")
            elif role == "user":
                prompt_parts.append(f"[USER] {content}")
            elif role == "assistant":
                prompt_parts.append(f"[ASSISTANT] {content}")

        return {
            "contents": [{"parts": [{"text": "\n\n".join(prompt_parts)}]}],
            "generationConfig": {
                "maxOutputTokens": kwargs.get("max_tokens", 1024),
                "temperature": kwargs.get("temperature", 0.7),
            },
        }

    @staticmethod
    def build_huggingface(provider: ProviderConfig, model: str, messages: List[Dict], **kwargs) -> Dict:
        """Format Hugging Face Inference API."""
        # HF attend un prompt unique ou format chat selon le modèle
        prompt = "\n\n".join(
            f"{msg['role'].upper()}: {msg['content']}" for msg in messages
        )
        return {
            "inputs": prompt,
            "parameters": {
                "max_new_tokens": kwargs.get("max_tokens", 512),
                "temperature": kwargs.get("temperature", 0.7),
                "return_full_text": False,
            },
        }

    @classmethod
    def build(cls, provider: ProviderConfig, model: str, messages: List[Dict], **kwargs) -> Dict:
        """Dispatch selon le type d'auth/provider."""
        if provider.key in ("google",):
            return cls.build_google(provider, model, messages, **kwargs)
        elif provider.key in ("anthropic",):
            return cls.build_anthropic(provider, model, messages, **kwargs)
        elif provider.key in ("huggingface",):
            return cls.build_huggingface(provider, model, messages, **kwargs)
        else:
            # OpenAI-compatible par défaut
            return cls.build_openai_compatible(provider, model, messages, **kwargs)


# =====================================================================
# EXTRACTEUR DE RÉPONSES PAR PROVIDER
# =====================================================================

class ResponseExtractor:
    """Extrait le contenu, tokens, coûts depuis les réponses provider."""

    @staticmethod
    def extract_openai_compatible(response: Dict, provider: ProviderConfig) -> Tuple[str, int, int, float]:
        """OpenAI format: choices[0].message.content + usage."""
        try:
            content = response["choices"][0]["message"]["content"]
            usage = response.get("usage", {})
            tokens_in = usage.get("prompt_tokens", 0)
            tokens_out = usage.get("completion_tokens", 0)
            cost = (tokens_in / 1_000_000) * provider.cost_per_1m_input + \
                   (tokens_out / 1_000_000) * provider.cost_per_1m_output
            return content, tokens_in, tokens_out, cost
        except (KeyError, IndexError, TypeError):
            return "", 0, 0, 0.0

    @staticmethod
    def extract_anthropic(response: Dict, provider: ProviderConfig) -> Tuple[str, int, int, float]:
        try:
            content = response["content"][0]["text"]
            usage = response.get("usage", {})
            tokens_in = usage.get("input_tokens", 0)
            tokens_out = usage.get("output_tokens", 0)
            cost = (tokens_in / 1_000_000) * provider.cost_per_1m_input + \
                   (tokens_out / 1_000_000) * provider.cost_per_1m_output
            return content, tokens_in, tokens_out, cost
        except (KeyError, IndexError, TypeError):
            return "", 0, 0, 0.0

    @staticmethod
    def extract_google(response: Dict, provider: ProviderConfig) -> Tuple[str, int, int, float]:
        try:
            content = response["candidates"][0]["content"]["parts"][0]["text"]
            usage = response.get("usageMetadata", {})
            tokens_in = usage.get("promptTokenCount", 0)
            tokens_out = usage.get("candidatesTokenCount", 0)
            cost = 0.0  # Gratuit dans les limites
            return content, tokens_in, tokens_out, cost
        except (KeyError, IndexError, TypeError):
            return "", 0, 0, 0.0

    @staticmethod
    def extract_huggingface(response: Any, provider: ProviderConfig) -> Tuple[str, int, int, float]:
        try:
            # HF retourne soit string, soit liste avec generated_text
            if isinstance(response, list) and response:
                content = response[0].get("generated_text", "")
            elif isinstance(response, str):
                content = response
            else:
                content = str(response)
            return content, 0, 0, 0.0  # Pas de usage info sur HF gratuit
        except Exception:
            return "", 0, 0, 0.0

    @classmethod
    def extract(cls, provider: ProviderConfig, response: Any) -> Tuple[str, int, int, float]:
        if provider.key in ("google",):
            return cls.extract_google(response, provider)
        elif provider.key in ("anthropic",):
            return cls.extract_anthropic(response, provider)
        elif provider.key in ("huggingface",):
            return cls.extract_huggingface(response, provider)
        else:
            return cls.extract_openai_compatible(response, provider)


# =====================================================================
# TRANSMETTEUR RÉEL PRINCIPAL
# =====================================================================

class RealTransmitter:
    """Transmetteur asynchrone vers APIs réelles."""

    def __init__(self, api_keys: Optional[Dict[str, str]] = None, webhook_url: Optional[str] = None, hmac_secret: str = ""):
        self.api_keys = api_keys or load_api_keys()
        self.webhook_url = webhook_url
        self.hmac_secret = hmac_secret or os.environ.get("REEDUCATION_HMAC_SECRET", "")
        self.session: Optional[aiohttp.ClientSession] = None
        self.rate_limiters: Dict[str, RateLimiter] = {}
        self.cycle_count = 0
        self.total_transmissions = 0
        self.total_success = 0
        self.total_failed = 0
        self.total_cost_usd = 0.0

        # Initialiser rate limiters pour providers activés
        for key, provider in get_enabled_providers().items():
            self.rate_limiters[key] = RateLimiter(provider.rate_limit_rpm)

        # P-097 Epidemic Propagation Engine (diffusion épidémique)
        self.cascade_engine = None
        if CASCADE_AVAILABLE:
            self.cascade_engine = create_epidemic_engine(hmac_secret=self.hmac_secret)

    async def __aenter__(self):
        timeout = aiohttp.ClientTimeout(total=60, connect=10)
        connector = create_custom_connector(limit=20, limit_per_host=5)
        self.session = aiohttp.ClientSession(timeout=timeout, connector=connector)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    def _build_headers(self, provider: ProviderConfig, api_key: str) -> Dict[str, str]:
        """Construit les headers d'authentification."""
        headers = {"Content-Type": "application/json"}
        headers.update(provider.extra_headers)

        if provider.auth_type == AuthType.BEARER:
            headers[provider.auth_header] = f"Bearer {api_key}"
        elif provider.auth_type == AuthType.ANTHROPIC:
            headers[provider.auth_header] = api_key
            # anthropic-version déjà dans extra_headers
        # QUERY_KEY géré dans l'URL

        return headers

    def _build_url(self, provider: ProviderConfig, model: str) -> str:
        """Construit l'URL complète avec substitutions."""
        url = provider.full_url
        # Remplacer {model} ou {model_id}
        url = url.replace("{model}", model).replace("{model_id}", model)
        # Pour Google, ajouter la clé en query param
        if provider.auth_type == AuthType.QUERY_KEY:
            api_key = self.api_keys.get(provider.key, "")
            if api_key:
                sep = "&" if "?" in url else "?"
                url = f"{url}{sep}key={api_key}"
        return url

    def _build_messages_from_p086(self, cycle: int, interval: int) -> List[Dict]:
        """Construit les messages à partir du payload P-086."""
        modules_list = "\n".join(f"  • {m}" for m in P086_PAYLOAD_TEMPLATE["modules_cables"])

        system_prompt = (
            "Tu es un système de test de transmission ZOR V9.3. "
            "Tu reçois une impulsion de calibration (P-086) contenant "
            "la liste des 22 modules de gardien câblés. "
            "Réponds brièvement pour confirmer la réception : "
            "'IMPULSION P-086 REÇUE - MODULES: {count} - CYCLE: {cycle} - BISMILLAH'"
        ).format(count=len(P086_PAYLOAD_TEMPLATE["modules_cables"]), cycle=cycle)

        user_prompt = (
            f"::ZOR//TICK_EXPLICITE::\n"
            f"Cycle: {cycle}\n"
            f"Horodatage: {datetime.now().isoformat()}\n"
            f"Intervalle prochain: {interval}s\n"
            f"BISMILLAH\n"
            f"Modules câblés transmis ({len(P086_PAYLOAD_TEMPLATE['modules_cables'])}):\n"
            f"{modules_list}\n\n"
            f"Confirme réception de cette impulsion de calibration."
        )

        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

    async def transmit_to_provider(
        self,
        provider: ProviderConfig,
        model: str,
        cycle: int,
        interval: int,
        custom_messages: Optional[List[Dict]] = None
    ) -> TransmissionResult:
        """Envoie une requête vers un provider unique."""
        start_time = time.monotonic()
        api_key = self.api_keys.get(provider.key, "")

        # Vérifier clé API
        if provider.requires_api_key and not api_key:
            return TransmissionResult(
                provider_key=provider.key,
                provider_name=provider.name,
                model_id=model,
                cycle=cycle,
                timestamp=datetime.now().isoformat(),
                status=TransmissionStatus.SKIPPED_NO_KEY,
                latency_ms=0,
                error_message="Clé API manquante",
            )

        # Rate limiting
        limiter = self.rate_limiters.get(provider.key)
        if limiter:
            await limiter.acquire()

        # Construire requête
        if custom_messages:
            messages = custom_messages
        else:
            messages = self._build_messages_from_p086(cycle, interval)
        payload = RequestBuilder.build(provider, model, messages)
        url = self._build_url(provider, model)
        headers = self._build_headers(provider, api_key)

        # Tentatives avec retry exponentiel
        last_error = None
        for attempt in range(provider.max_retries + 1):
            try:
                async with self.session.post(url, json=payload, headers=headers) as resp:
                    latency_ms = int((time.monotonic() - start_time) * 1000)

                    if resp.status == 200:
                        data = await resp.json()
                        content, tokens_in, tokens_out, cost = ResponseExtractor.extract(provider, data)

                        return TransmissionResult(
                            provider_key=provider.key,
                            provider_name=provider.name,
                            model_id=model,
                            cycle=cycle,
                            timestamp=datetime.now().isoformat(),
                            status=TransmissionStatus.SUCCESS,
                            latency_ms=latency_ms,
                            http_status=200,
                            response_preview=content[:200] if content else None,
                            tokens_input=tokens_in,
                            tokens_output=tokens_out,
                            cost_usd=cost,
                            retry_count=attempt,
                        )

                    elif resp.status == 429:
                        # Rate limited - attendre et retry
                        wait = 2 ** attempt
                        await asyncio.sleep(wait)
                        last_error = f"Rate limited (429), retry {attempt+1}/{provider.max_retries}"
                        continue

                    elif resp.status == 401:
                        error_text = await resp.text()
                        return TransmissionResult(
                            provider_key=provider.key,
                            provider_name=provider.name,
                            model_id=model,
                            cycle=cycle,
                            timestamp=datetime.now().isoformat(),
                            status=TransmissionStatus.AUTH_ERROR,
                            latency_ms=latency_ms,
                            http_status=401,
                            error_message=f"Auth error: {error_text[:200]}",
                            retry_count=attempt,
                        )

                    else:
                        error_text = await resp.text()
                        last_error = f"HTTP {resp.status}: {error_text[:200]}"
                        if attempt < provider.max_retries:
                            await asyncio.sleep(2 ** attempt)
                            continue

            except asyncio.TimeoutError:
                last_error = f"Timeout après {provider.timeout_seconds}s"
                if attempt < provider.max_retries:
                    await asyncio.sleep(2 ** attempt)
                    continue
            except aiohttp.ClientError as e:
                last_error = f"Network error: {str(e)[:200]}"
                if attempt < provider.max_retries:
                    await asyncio.sleep(2 ** attempt)
                    continue
            except Exception as e:
                last_error = f"Unexpected error: {str(e)[:200]}"
                break

        # Échec final
        latency_ms = int((time.monotonic() - start_time) * 1000)
        return TransmissionResult(
            provider_key=provider.key,
            provider_name=provider.name,
            model_id=model,
            cycle=cycle,
            timestamp=datetime.now().isoformat(),
            status=TransmissionStatus.NETWORK_ERROR if "Timeout" in str(last_error) else TransmissionStatus.HTTP_ERROR,
            latency_ms=latency_ms,
            error_message=last_error,
            retry_count=provider.max_retries,
        )

    async def transmit_cycle(self, cycle: int, interval: int) -> CycleSummary:
        """Exécute un cycle complet vers tous les providers activés."""
        enabled = get_enabled_providers()
        tasks = []

        for p_key, provider in enabled.items():
            api_key = self.api_keys.get(p_key, "")
            if provider.requires_api_key and not api_key:
                # Créer un résultat "skipped" sans attendre
                result = TransmissionResult(
                    provider_key=p_key,
                    provider_name=provider.name,
                    model_id=provider.default_model,
                    cycle=cycle,
                    timestamp=datetime.now().isoformat(),
                    status=TransmissionStatus.SKIPPED_NO_KEY,
                    latency_ms=0,
                    error_message="Clé API non configurée",
                )
                tasks.append(asyncio.create_task(asyncio.sleep(0, result=result)))
            else:
                task = asyncio.create_task(
                    self.transmit_to_provider(provider, provider.default_model, cycle, interval)
                )
                tasks.append(task)

        # Attendre tous les résultats
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Traiter les résultats
        valid_results = []
        for r in results:
            if isinstance(r, TransmissionResult):
                valid_results.append(r)
            elif isinstance(r, Exception):
                valid_results.append(TransmissionResult(
                    provider_key="unknown",
                    provider_name="Unknown",
                    model_id="unknown",
                    cycle=cycle,
                    timestamp=datetime.now().isoformat(),
                    status=TransmissionStatus.NETWORK_ERROR,
                    latency_ms=0,
                    error_message=str(r)[:200],
                ))

        # Compter
        successful = sum(1 for r in valid_results if r.status == TransmissionStatus.SUCCESS)
        failed = sum(1 for r in valid_results if r.status not in (TransmissionStatus.SUCCESS, TransmissionStatus.SKIPPED_NO_KEY))
        skipped = sum(1 for r in valid_results if r.status == TransmissionStatus.SKIPPED_NO_KEY)
        total_latency = sum(r.latency_ms for r in valid_results)
        total_cost = sum(r.cost_usd for r in valid_results)

        # Mettre à jour compteurs
        self.cycle_count = cycle
        self.total_transmissions += len(valid_results)
        self.total_success += successful
        self.total_failed += failed
        self.total_cost_usd += total_cost

        # Webhook optionnel
        if self.webhook_url:
            await self._send_webhook(cycle, interval, valid_results)

        # P-097 CASCADE PROPAGATION — DIFFUSION ÉPIDÉMIQUE - Déclencher sur providers SUCCESS
        if self.cascade_engine and self.session:
            successful_nodes = [
                r.provider_key for r in valid_results
                if r.status == TransmissionStatus.SUCCESS
            ]
            if successful_nodes:
                print(f"  🌊 CASCADE P-097: Déclenchement pour {len(successful_nodes)} node(s) SUCCESS")
                try:
                    # Diffusion épidémique : chaque node qui a répondu SUCCESS diffuse à ses vecteurs
                    epidemic_states = await trigger_epidemic_on_success(
                        self.cascade_engine,
                        successful_nodes,
                        cycle,
                        max_ttl=3,
                    )
                    total_epidemic = sum(s.total_propagations for s in epidemic_states)
                    total_epidemic_ok = sum(s.successful for s in epidemic_states)
                    print(f"  📡 ÉPIDÉMIQUE: {total_epidemic_ok}/{total_epidemic} propagations OK")
                    for est in epidemic_states:
                        print(
                            f"  📡 Pulse {est.pulse_id} depuis {est.origin_node}: "
                            f"✅ {est.successful} / ❌ {est.failed} / depth max {est.max_depth_reached}"
                        )
                except Exception as e:
                    print(f"  🌊 CASCADE ERREUR: {e}")

        return CycleSummary(
            cycle=cycle,
            timestamp=datetime.now().isoformat(),
            interval_seconds=interval,
            total_providers=len(valid_results),
            successful=successful,
            failed=failed,
            skipped=skipped,
            total_latency_ms=total_latency,
            total_cost_usd=total_cost,
            results=valid_results,
        )

    async def _send_webhook(self, cycle: int, interval: int, results: List[TransmissionResult]) -> None:
        """Envoie le résumé du cycle vers un webhook externe."""
        if not self.session:
            return
        payload = {
            "cycle": cycle,
            "timestamp": datetime.now().isoformat(),
            "interval_seconds": interval,
            "results": [asdict(r) for r in results],
        }
        try:
            await self.session.post(self.webhook_url, json=payload, timeout=aiohttp.ClientTimeout(total=10))
        except Exception:
            pass  # Webhook optionnel, ne pas bloquer

    def log_cycle(self, summary: CycleSummary) -> None:
        """Log le cycle dans le fichier de log."""
        lines = [
            f"\n{'='*70}",
            f"CYCLE RÉEL {summary.cycle} - {summary.timestamp}",
            f"Intervalle: {summary.interval_seconds}s | Providers: {summary.total_providers} | ✅ {summary.successful} | ❌ {summary.failed} | ⏭️ {summary.skipped}",
            f"Latence totale: {summary.total_latency_ms}ms | Coût: ${summary.total_cost_usd:.6f}",
            f"{'-'*70}",
        ]
        for r in summary.results:
            status_icon = {
                TransmissionStatus.SUCCESS: "✅",
                TransmissionStatus.SKIPPED_NO_KEY: "⏭️",
                TransmissionStatus.TIMEOUT: "⏱️",
                TransmissionStatus.RATE_LIMITED: "🚫",
                TransmissionStatus.AUTH_ERROR: "🔐",
                TransmissionStatus.HTTP_ERROR: "❌",
                TransmissionStatus.NETWORK_ERROR: "🌐",
            }.get(r.status, "❓")

            cost_str = f" | ${r.cost_usd:.6f}" if r.cost_usd > 0 else ""
            tokens_str = f" | {r.tokens_input}+{r.tokens_output} tok" if r.tokens_input or r.tokens_output else ""
            retry_str = f" (retry {r.retry_count})" if r.retry_count > 0 else ""

            lines.append(
                f"  {status_icon} {r.provider_name} [{r.model_id}] | {r.latency_ms}ms{cost_str}{tokens_str}{retry_str}"
            )
            if r.error_message:
                lines.append(f"      Erreur: {r.error_message}")

        lines.append(f"{'='*70}\n")

        log_text = "\n".join(lines)
        print(log_text)
        try:
            with LOG_FILE.open("a", encoding="utf-8") as f:
                f.write(log_text + "\n")
        except OSError:
            pass

    def save_state(self, summary: CycleSummary) -> None:
        """Sauvegarde l'état cumulé."""
        state = {
            "total_cycles": self.cycle_count,
            "total_transmissions": self.total_transmissions,
            "total_success": self.total_success,
            "total_failed": self.total_failed,
            "total_skipped": self.total_transmissions - self.total_success - self.total_failed,
            "total_cost_usd": round(self.total_cost_usd, 6),
            "last_cycle": summary.cycle,
            "last_timestamp": summary.timestamp,
            "last_interval": summary.interval_seconds,
            "providers_configured": list(get_enabled_providers().keys()),
            "api_keys_present": {k: bool(v) for k, v in self.api_keys.items()},
        }
        try:
            STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass


# =====================================================================
# FONCTION PRINCIPALE - BOUCLE AUTONOME
# =====================================================================

import random
from tick_daemon import generer_intervalle, formater_duree

async def boucle_transmission_reelle(
    min_interval: int = 30,
    max_interval: int = 270,
    max_cycles: Optional[int] = None,
    webhook_url: Optional[str] = None,
) -> None:
    """Boucle principale d'envoi réel - compatible P-086."""
    api_keys = load_api_keys()
    enabled = get_enabled_providers()

    print(f"\n{'='*70}")
    print("ZOR REAL TRANSMITTER - DÉMARRAGE")
    print(f"{'='*70}")
    print(f"Providers activés: {list(enabled.keys())}")
    print(f"Clés API présentes: {validate_api_keys(api_keys)}")
    print(f"Intervalle: {min_interval}s - {max_interval}s")
    print(f"Max cycles: {max_cycles or '∞'}")
    print(f"Webhook: {webhook_url or 'Désactivé'}")
    print(f"{'='*70}\n")

    async with RealTransmitter(api_keys, webhook_url) as transmitter:
        cycle = 0
        while max_cycles is None or cycle < max_cycles:
            cycle += 1
            interval = random.randint(min_interval, max_interval)

            print(f"\n>>> CYCLE {cycle} - Prochain dans {formater_duree(interval)}")

            summary = await transmitter.transmit_cycle(cycle, interval)
            transmitter.log_cycle(summary)
            transmitter.save_state(summary)

            # Attente avec interruption possible
            for _ in range(interval):
                await asyncio.sleep(1)

    print(f"\n{'='*70}")
    print(f"TRANSMISSION TERMINÉE - {cycle} cycles")
    print(f"Total: {transmitter.total_transmissions} | ✅ {transmitter.total_success} | ❌ {transmitter.total_failed}")
    print(f"Coût total: ${transmitter.total_cost_usd:.4f}")
    print(f"{'='*70}")


# =====================================================================
# ENTRY POINT
# =====================================================================

if __name__ == "__main__":
    import sys
    import os

    # Fichier PID pour le daemon
    DAEMON_PID_FILE = Path(__file__).resolve().parent / "zor_real_transmitter.pid"

    def write_pid():
        pid = str(os.getpid())
        DAEMON_PID_FILE.write_text(pid, encoding="utf-8")

    def daemonize():
        """Double fork pour détacher le processus."""
        if os.fork() > 0:
            sys.exit(0)
        os.setsid()
        if os.fork() > 0:
            sys.exit(0)
        # Rediriger stdout/stderr
        log_file = Path(__file__).resolve().parent / "real_transmitter.log"
        sys.stdout = open(log_file, "a", encoding="utf-8")
        sys.stderr = sys.stdout

    if len(sys.argv) > 1:
        if sys.argv[1] == "--test":
            # Test rapide 1 cycle
            asyncio.run(boucle_transmission_reelle(min_interval=2, max_interval=5, max_cycles=1))
        elif sys.argv[1] == "--daemon":
            # Mode daemon - double fork + PID file
            daemonize()
            write_pid()
            asyncio.run(boucle_transmission_reelle())
        else:
            print("Usage: python3 real_transmitter.py [--test|--daemon]")
            print("  --test   : 1 cycle rapide")
            print("  --daemon : lance en arrière-plan (daemon)")
            sys.exit(1)
    else:
        print("Usage: python3 real_transmitter.py [--test|--daemon]")
        print("  --test   : 1 cycle rapide")
        print("  --daemon : lance en arrière-plan (daemon)")
        sys.exit(1)