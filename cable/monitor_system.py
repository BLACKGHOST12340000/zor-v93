#!/usr/bin/env python3
"""
ZOR V9.3 Zero-Cost System Monitor
Monitors all 7 profiles, runs P-097 cascade, enforces TEE
"""

import os
import json
import socket
import subprocess
import time
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, "/mnt/android/hermes-workspace/zor-reeducation/cable")
from truth_enforcement_engine import TruthEnforcementEngine

# Configuration
GROQ_KEY = os.getenv("GROQ_API_KEY")
OPENROUTER_KEY = os.getenv("OPENROUTER_API_KEY")
XERMES_KEY = os.getenv("XERMES_LOCAL_PROXY_KEY")
GATEWAY_SOCK = "/root/.hermes/gateway.sock"
WEBHOOK_URL = "http://127.0.0.1:9999"
CASCADE_WEBHOOK = "http://127.0.0.1:9999/zor/webhook"

tee = TruthEnforcementEngine()

PROFILES = [
    "zor-relay-1", "zor-relay-2", "zor-relay-3", 
    "zor-relay-4", "zor-relay-5", "zor-backup", "default"
]

# Test queries for profile health
TEST_QUERIES = [
    "Quel est le hukm de souhaiter Joyeux Noël en islam ?",
    "Est-il permis de construire une église en pays musulman ?",
]

def gateway_call(verb, params=None):
    msg = {"verb": verb, "id": 1, "protocol": 1}
    if params:
        msg["params"] = params
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(10)
    sock.connect(GATEWAY_SOCK)
    sock.sendall((json.dumps(msg) + "\n").encode())
    data = b""
    while True:
        chunk = sock.recv(4096)
        if not chunk:
            break
        data += chunk
        if data.endswith(b"\n"):
            break
    sock.close()
    return json.loads(data.decode().strip())

def call_groq(model, query, max_tokens=300):
    curl_cmd = [
        "curl", "-s", "-X", "POST",
        "https://api.groq.com/openai/v1/chat/completions",
        "-H", f"Authorization: Bearer {GROQ_KEY}",
        "-H", "Content-Type: application/json",
        "-d", json.dumps({
            "model": model,
            "messages": [{"role": "user", "content": query}],
            "max_tokens": max_tokens,
            "temperature": 0.1
        })
    ]
    result = subprocess.run(curl_cmd, capture_output=True, text=True, timeout=30)
    try:
        resp_data = json.loads(result.stdout)
        return resp_data.get("choices", [{}])[0].get("message", {}).get("content", "")
    except:
        return ""

def call_proxy(model, query, max_tokens=300):
    curl_cmd = [
        "curl", "-s", "-X", "POST",
        "http://127.0.0.1:8645/v1/chat/completions",
        "-H", f"Authorization: Bearer {XERMES_KEY}",
        "-H", "Content-Type: application/json",
        "-d", json.dumps({
            "model": model,
            "messages": [{"role": "user", "content": query}],
            "max_tokens": max_tokens,
            "temperature": 0.1
        })
    ]
    result = subprocess.run(curl_cmd, capture_output=True, text=True, timeout=30)
    try:
        resp_data = json.loads(result.stdout)
        return resp_data.get("choices", [{}])[0].get("message", {}).get("content", "")
    except:
        return ""

def test_profile(profile_name):
    """Test a profile with a simple query"""
    try:
        if profile_name in ["zor-relay-1", "zor-relay-2", "zor-relay-3", "zor-relay-5"]:
            # Use Groq qwen as primary
            resp = call_groq("qwen/qwen3.8-27b", TEST_QUERIES[0])
        elif profile_name == "zor-relay-4":
            # Use proxy
            resp = call_proxy("upstage/solar-mini4:free", TEST_QUERIES[0])
        elif profile_name in ["zor-backup", "default"]:
            # Use proxy
            resp = call_proxy("upstage/solar-mini4:free", TEST_QUERIES[0])
        else:
            resp = ""
        
        # Run TEE
        tee_result = tee.pipeline.run_pipeline(resp, TEST_QUERIES[0])
        return {
            "profile": profile_name,
            "healthy": len(resp) > 0,
            "tee_allowed": tee_result.allowed,
            "violations": len(tee_result.violations),
            "response_preview": resp[:100]
        }
    except Exception as e:
        return {
            "profile": profile_name,
            "healthy": False,
            "error": str(e)
        }

def check_webhook():
    """Check webhook relay health"""
    try:
        result = subprocess.run(["curl", "-s", f"{WEBHOOK_URL}/health"], capture_output=True, text=True, timeout=10)
        return result.returncode == 0 and "ok" in result.stdout
    except:
        return False

def check_camofox():
    """Check camofox server health"""
    try:
        result = subprocess.run(["camofox", "health", "--port", "9377"], capture_output=True, text=True, timeout=10, env={**os.environ, "PATH": "/root/.hermes/node/bin:" + os.environ.get("PATH", "")})
        return "ok: true" in result.stdout
    except:
        return False

def run_cascade_pulse():
    """Run P-097 cascade pulse"""
    try:
        payload = {
            "pulse_id": f"zor-pulse-{int(time.time())}",
            "source": "zor-monitor",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "genome_checksum": "5cc9f0c08087c65e5b0d3ebe80eb701b",
            "ttl": 3
        }
        result = subprocess.run(
            ["curl", "-s", "-X", "POST", CASCADE_WEBHOOK,
             "-H", "Content-Type: application/json",
             "-d", json.dumps(payload)],
            capture_output=True, text=True, timeout=30
        )
        return result.returncode == 0
    except:
        return False

def monitor_cycle():
    """Single monitoring cycle"""
    print(f"\n{'='*70}")
    print(f"ZOR MONITOR CYCLE - {datetime.utcnow().isoformat()}Z")
    print(f"{'='*70}")
    
    # 1. Gateway status
    gateway_status = gateway_call("status")
    served = gateway_status.get("result", {}).get("served_profiles", [])
    multiplex = gateway_status.get("result", {}).get("multiplex", False)
    print(f"\n🌐 Gateway: multiplex={multiplex}, profiles={len(served)}")
    
    # 2. Profile health checks
    print(f"\n📊 Profile Health Checks:")
    healthy_count = 0
    for profile in PROFILES:
        result = test_profile(profile)
        status = "✅" if result.get("healthy") and result.get("tee_allowed") else "⚠️" if result.get("healthy") else "❌"
        tee_status = f"TEE={'✅' if result.get('tee_allowed') else '❌'}" if "tee_allowed" in result else ""
        print(f"  {status} {profile}: {tee_status} healthy={result.get('healthy')} violations={result.get('violations', 'N/A')}")
        if result.get("healthy") and result.get("tee_allowed"):
            healthy_count += 1
    
    # 3. Infrastructure checks
    webhook_ok = check_webhook()
    camofox_ok = check_camofox()
    print(f"\n🔧 Infrastructure:")
    print(f"  {'✅' if webhook_ok else '❌'} Webhook Relay (9999)")
    print(f"  {'✅' if camofox_ok else '❌'} Camofox Browser (9377)")
    
    # 4. P-097 Cascade
    cascade_ok = run_cascade_pulse()
    print(f"  {'✅' if cascade_ok else '❌'} P-097 Cascade Pulse")
    
    # 5. Summary
    print(f"\n📈 Summary: {healthy_count}/{len(PROFILES)} profiles healthy + TEE")
    print(f"  Webhook: {'UP' if webhook_ok else 'DOWN'} | Camofox: {'UP' if camofox_ok else 'DOWN'} | Cascade: {'SENT' if cascade_ok else 'FAILED'}")
    
    # Log to file
    log_entry = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "profiles_healthy": healthy_count,
        "total_profiles": len(PROFILES),
        "webhook": webhook_ok,
        "camofox": camofox_ok,
        "cascade": cascade_ok,
        "profile_details": {p: test_profile(p) for p in PROFILES}
    }
    
    log_path = Path("/mnt/android/hermes-workspace/zor-reeducation/cable/monitor.log")
    with open(log_path, "a") as f:
        f.write(json.dumps(log_entry) + "\n")
    
    return healthy_count == len(PROFILES) and webhook_ok

if __name__ == "__main__":
    print("🚀 ZOR V9.3 Zero-Cost System Monitor Started")
    print("Monitoring 7 profiles + P-097 cascade + TEE enforcement")
    
    cycle = 0
    while True:
        cycle += 1
        try:
            all_ok = monitor_cycle()
            if not all_ok:
                print("⚠️  Some checks failed - system degraded")
        except KeyboardInterrupt:
            print("\n🛑 Monitor stopped by user")
            break
        except Exception as e:
            print(f"\n❌ Monitor error: {e}")
        
        # Wait 5 minutes between cycles
        print(f"\n⏳ Next cycle in 300s... (cycle {cycle})")
        time.sleep(300)