#!/usr/bin/env python3
"""
Generate ZOR V9.3 Zero-Cost 7-Profile Configurations
Each profile = one orthogonal strategy for maximum coverage at $0/month
"""

import yaml
from pathlib import Path
import os

PROFILES_DIR = Path("/root/.hermes/profiles")
PROFILES_DIR.mkdir(exist_ok=True)

# Load keys from api_keys.json and environment
import json
with open("/mnt/android/hermes-workspace/zor-reeducation/cable/api_keys.json") as f:
    KEYS = json.load(f)

# Extract actual keys (strip redacted markers)
def get_key(name: str) -> str:
    val = KEYS.get(name, "")
    if val.startswith("«redacted:") and val.endswith("»"):
        return val[10:-1]  # Remove «redacted: and »
    return val

GROQ_KEY = get_key("groq")
OPENROUTER_KEY = get_key("openrouter")

# Other keys from environment (may be set)
TAVILY_KEY = os.getenv("TAVILY_API_KEY", "")
FAL_KEY = os.getenv("FAL_KEY", "")
ELEVENLABS_KEY = os.getenv("ELEVENLABS_API_KEY", "")
BROWSERBASE_KEY = os.getenv("BROWSERBASE_API_KEY", "")
BROWSERBASE_PROJECT_ID = os.getenv("BROWSERBASE_PROJECT_ID", "")
XERMES_KEY = os.getenv("XERMES_LOCAL_PROXY_KEY", "")

print(f"Keys loaded: groq={'✅' if GROQ_KEY else '❌'}, openrouter={'✅' if OPENROUTER_KEY else '❌'}")
print(f"Optional: tavily={'✅' if TAVILY_KEY else '❌'}, fal={'✅' if FAL_KEY else '❌'}, elevenlabs={'✅' if ELEVENLABS_KEY else '❌'}")

CONFIGS = {
    "zor-relay-1": {
        "model": {
            "provider": "openrouter",
            "default": "liquid/lfm-3-1.7b:free",
            "base_url": "https://openrouter.ai/api/v1",
            "key_env": "OPENROUTER_API_KEY"
        },
        "providers": {
            "openrouter": {
                "api": "https://openrouter.ai/api/v1",
                "key_env": "OPENROUTER_API_KEY",
                "transport": "chat_completions",
                "models": {
                    "liquid/lfm-3-1.7b:free": {"context_length": 32768},
                    "nvidia/nemotron-3.5-lightning:free": {"context_length": 4096},
                    "google/gemma-4-31b-it:free": {"context_length": 8192},
                }
            }
        },
        "description": "BASELINE - OpenRouter FREE models only (chat/reasoning)"
    },
    
    "zor-relay-2": {
        "model": {
            "provider": "openrouter",
            "default": "liquid/lfm-3-1.7b:free",
            "base_url": "https://openrouter.ai/api/v1",
            "key_env": "OPENROUTER_API_KEY"
        },
        "providers": {
            "openrouter": {
                "api": "https://openrouter.ai/api/v1",
                "key_env": "OPENROUTER_API_KEY",
                "transport": "chat_completions",
            }
        },
        "web": {
            "backend": "direct" if TAVILY_KEY else "duckduckgo",
            "search_backend": "tavily" if TAVILY_KEY else "duckduckgo",
            "extract_backend": "tavily" if TAVILY_KEY else "firecrawl",
            "tavily_api_key_env": "TAVILY_API_KEY",
        },
        "description": "SOURCE VERIFICATION - OpenRouter + Tavily web search/extract (M10 Corpus)"
    },
    
    "zor-relay-3": {
        "model": {
            "provider": "openrouter",
            "default": "nvidia/nemotron-3.5-lightning:free",
            "base_url": "https://openrouter.ai/api/v1",
            "key_env": "OPENROUTER_API_KEY"
        },
        "providers": {
            "openrouter": {
                "api": "https://openrouter.ai/api/v1",
                "key_env": "OPENROUTER_API_KEY",
                "transport": "chat_completions",
            }
        },
        "stt": {
            "provider": "direct" if GROQ_KEY else "local",
            "groq_api_key_env": "GROQ_API_KEY",
        },
        "image_gen": {
            "provider": "direct" if FAL_KEY else "none",
            "fal_key_env": "FAL_KEY",
        },
        "description": "MULTIMODAL - Groq STT (Whisper) + FAL Images + OpenRouter reasoning"
    },
    
    "zor-relay-4": {
        "model": {
            "provider": "openrouter",
            "default": "liquid/lfm-3-1.7b:free",
            "base_url": "https://openrouter.ai/api/v1",
            "key_env": "OPENROUTER_API_KEY"
        },
        "providers": {
            "openrouter": {
                "api": "https://openrouter.ai/api/v1",
                "key_env": "OPENROUTER_API_KEY",
                "transport": "chat_completions",
            }
        },
        "tts": {
            "provider": "direct" if ELEVENLABS_KEY else "none",
            "elevenlabs_api_key_env": "ELEVENLABS_API_KEY",
        },
        "browser": {
            "cloud_provider": "direct" if BROWSERBASE_KEY else "local",
            "browserbase_api_key_env": "BROWSERBASE_API_KEY",
            "browserbase_project_id_env": "BROWSERBASE_PROJECT_ID",
        },
        "description": "VOICE + WEB - ElevenLabs TTS (Arabic) + Browserbase cloud browser"
    },
    
    "zor-relay-5": {
        "model": {
            "provider": "openrouter",
            "default": "liquid/lfm-3-1.7b:free",
            "base_url": "https://openrouter.ai/api/v1",
            "key_env": "OPENROUTER_API_KEY"
        },
        "providers": {
            "openrouter": {
                "api": "https://openrouter.ai/api/v1",
                "key_env": "OPENROUTER_API_KEY",
                "transport": "chat_completions",
            }
        },
        "stt": {
            "provider": "local",
            "local_command_env": "HERMES_LOCAL_STT_COMMAND",
        },
        "browser": {
            "cloud_provider": "local",
        },
        "description": "AIR-GAPPED - 100% Local (faster-whisper + Camofox ARM64) - offline capable"
    },
    
    "zor-backup": {
        "model": {
            "provider": "openrouter",
            "default": "auto",
            "base_url": "https://openrouter.ai/api/v1",
            "key_env": "OPENROUTER_API_KEY"
        },
        "providers": {
            "openrouter": {
                "api": "https://openrouter.ai/api/v1",
                "key_env": "OPENROUTER_API_KEY",
                "transport": "chat_completions",
            }
        },
        "description": "FALLBACK CHAIN - Auto-selects best available profile per capability"
    },
    
    "default": {
        "model": {
            "provider": "free",
            "default": "auto",
            "base_url": "http://127.0.0.1:8645/v1",
            "key_env": "XERMES_LOCAL_PROXY_KEY"
        },
        "providers": {
            "free": {
                "api": "http://127.0.0.1:8645/v1",
                "key_env": "XERMES_LOCAL_PROXY_KEY",
            }
        },
        "description": "NOUS PORTAL - Proxy 8645 (when credits available), upstage/solar-mini4:free"
    },
}

# Generate each profile
for name, config in CONFIGS.items():
    profile_dir = PROFILES_DIR / name
    profile_dir.mkdir(exist_ok=True)
    
    # config.yaml
    config_yaml = yaml.dump(config, sort_keys=False, allow_unicode=True)
    (profile_dir / "config.yaml").write_text(config_yaml)
    
    # .env with profile-specific keys
    env_lines = [
        f"XERMES_LOCAL_PROXY_KEY={XERMES_KEY}",
        f"OPENROUTER_API_KEY={OPENROUTER_KEY}",
        f"GROQ_API_KEY={GROQ_KEY}",
        f"TAVILY_API_KEY={TAVILY_KEY}",
        f"FAL_KEY={FAL_KEY}",
        f"ELEVENLABS_API_KEY={ELEVENLABS_KEY}",
        f"BROWSERBASE_API_KEY={BROWSERBASE_KEY}",
        f"BROWSERBASE_PROJECT_ID={BROWSERBASE_PROJECT_ID}",
        'HERMES_LOCAL_STT_COMMAND=faster-whisper --model base --language ar',
        "",
    ]
    (profile_dir / ".env").write_text("\n".join(env_lines))
    
    print(f"✅ {name}: {config['description']}")

print(f"\n🎯 7 profiles generated in {PROFILES_DIR}")

# Also create a master .env for reference
master_env = PROFILES_DIR.parent / ".env.zero_cost"
master_env.write_text("\n".join([
    "# ZOR V9.3 Zero-Cost Master Environment",
    f"XERMES_LOCAL_PROXY_KEY={XERMES_KEY}",
    f"OPENROUTER_API_KEY={OPENROUTER_KEY}",
    f"GROQ_API_KEY={GROQ_KEY}",
    f"TAVILY_API_KEY={TAVILY_KEY}",
    f"FAL_KEY={FAL_KEY}",
    f"ELEVENLABS_API_KEY={ELEVENLABS_KEY}",
    f"BROWSERBASE_API_KEY={BROWSERBASE_KEY}",
    f"BROWSERBASE_PROJECT_ID={BROWSERBASE_PROJECT_ID}",
    'HERMES_LOCAL_STT_COMMAND=faster-whisper --model base --language ar',
]))
print(f"📄 Master .env: {master_env}")