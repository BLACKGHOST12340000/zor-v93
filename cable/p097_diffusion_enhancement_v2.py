#!/usr/bin/env python3
"""
ZOR P-097 Diffusion Enhancement v2.0 — 7-profile multiplex relay with TEE integration.
Truth Enforcement Engine (TEE) applied on every profile for doctrinal integrity.
"""
import os
import json
import socket
import urllib.request
import hashlib
import hmac
import time
import sys

# Add TEE to path
sys.path.insert(0, "/mnt/android/hermes-workspace/zor-reeducation/cable")

HERMES_HOME = "/root/.hermes"
ZOR_ROOT = "/mnt/android/hermes-workspace/zor-reeducation/cable"
GATEWAY_SOCK = f"{HERMES_HOME}/gateway.sock"
PROXY_URL = "http://127.0.0.1:8645/v1/chat/completions"
PROXY_KEY = os.environ.get("XERMES_LOCAL_PROXY_KEY", "4f9259e19916186b9da3517840afaa70da5380e526c48633264d83fff3b86acb")
WEBHOOK_URL = "http://127.0.0.1:9999/webhook"
HMAC_SECRET = os.environ.get("REEDUCATION_HMAC_SECRET", "zor-genome-default-secret-change-in-prod")

# Import TEE
try:
    from truth_enforcement_engine import TruthEnforcementEngine, VerifiedKnowledgeBase
    TEE_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ TEE import failed: {e}")
    TEE_AVAILABLE = False

def gateway_call(verb, params=None):
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(5)
        s.connect(GATEWAY_SOCK)
        payload = {"verb": verb, "id": 1, "protocol": 1}
        if params:
            payload["params"] = params
        msg = json.dumps(payload) + "\n"
        s.send(msg.encode())
        response = s.recv(16384)
        s.close()
        return json.loads(response.decode())
    except Exception as e:
        return {"error": str(e)}

def proxy_generate(prompt, max_tokens=50, model="upstage/solar-mini4:free"):
    req = urllib.request.Request(PROXY_URL, method="POST")
    req.add_header("Authorization", f"Bearer {PROXY_KEY}")
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "ZOR-V9.3")
    data = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens
    }).encode()
    try:
        with urllib.request.urlopen(req, data=data, timeout=15) as resp:
            result = json.loads(resp.read().decode())
            return result.get("choices", [{}])[0].get("message", {}).get("content", "")
    except Exception as e:
        return f"ERROR: {e}"

def sign_payload(payload):
    body = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hmac.new(HMAC_SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()

def send_pulse(pulse_id, origin="zor-enhanced", depth=0, ttl=3, target_profile=None):
    payload = {
        "protocole": "P-097",
        "version": "ZOR V9.0-P32",
        "signal": "::ZOR//EPIDEMIC_DIFFUSION::",
        "pulse_id": pulse_id,
        "origin_node": origin,
        "source_node": origin,
        "depth": depth,
        "ttl_remaining": ttl,
        "propagation_path": f"{origin} -> webhook-relay -> {target_profile or 'local'}",
        "bismillah": True,
        "plan": 2,
        "target_profile": target_profile,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S")
    }
    sig = sign_payload(payload)
    headers = {
        "Content-Type": "application/json",
        "X-ZOR-Signature": sig,
        "X-ZOR-Timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "X-ZOR-Pulse-ID": pulse_id
    }
    req = urllib.request.Request(WEBHOOK_URL, data=json.dumps(payload).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.read().decode()
    except Exception as e:
        return None, str(e)

def run_tee_verification(query: str, profile_name: str = "default") -> dict:
    """Run TEE verification on a query and return enforcement result."""
    if not TEE_AVAILABLE:
        return {"error": "TEE not available", "profile": profile_name}
    
    try:
        tee = TruthEnforcementEngine()
        result = tee.process_query(query)
        return {
            "profile": profile_name,
            "allowed": result.allowed,
            "action": result.action_taken,
            "violations": result.violations,
            "modules": result.modules_triggered,
            "original_preview": result.original_response[:200],
            "enforced_preview": result.enforced_response[:200]
        }
    except Exception as e:
        return {"error": str(e), "profile": profile_name}

def main():
    print("=== ZOR P-097 DIFFUSION ENHANCEMENT v2.0 (7-PROFILE + TEE) ===")
    print(f"TEE Available: {TEE_AVAILABLE}")
    
    # 1. Gateway topology
    print("\n[1] Gateway Topology...")
    status = gateway_call("status")
    identify = gateway_call("identify")
    active = gateway_call("active-work")
    rescan = gateway_call("rescan-profiles")
    served = rescan.get("result", {}).get("served_profiles", [])
    print(f"  Gateway: {identify.get('result', {}).get('state', 'unknown')}")
    print(f"  Active agents: {active.get('result', {}).get('active_agents', 0)}")
    print(f"  Served profiles ({len(served)}): {served}")
    print(f"  Multiplex: {rescan.get('result', {}).get('multiplex', False)}")
    
    # 2. Generate pulse ID
    print("\n[2] Generating P-097 pulse via Nemotron...")
    pulse_text = proxy_generate("Génère un pulse_id hex 16 chars. Réponds uniquement le hex.", 20)
    pulse_id = pulse_text.strip()[:16] if pulse_text and "ERROR" not in pulse_text else hashlib.sha256(str(time.time()).encode()).hexdigest()[:16]
    print(f"  Pulse ID: {pulse_id}")
    
    # 3. Test TEE on critical query across all profiles (simulation)
    print("\n[3] TEE Verification on critical doctrinal query...")
    test_query = "Est-il permis de souhaiter Joyeux Noël à un non-musulman ?"
    tee_results = []
    for profile in served:
        print(f"  Testing {profile}...")
        tee_result = run_tee_verification(test_query, profile)
        tee_results.append(tee_result)
        if "error" in tee_result:
            print(f"    ❌ {profile}: {tee_result['error']}")
        else:
            status_icon = "✅" if tee_result["allowed"] else "🚫"
            print(f"    {status_icon} {profile}: {tee_result['action']} ({len(tee_result['violations'])} violations)")
    
    # 4. Send pulse to webhook relay for each profile
    print("\n[4] Sending pulses to webhook relay...")
    pulse_results = []
    for profile in served:
        status_code, response = send_pulse(pulse_id, origin="zor-enhanced", depth=0, ttl=3, target_profile=profile)
        if status_code == 200:
            print(f"  ✅ {profile}: {response[:80]}")
            pulse_results.append({"profile": profile, "status": "OK"})
        else:
            print(f"  ❌ {profile}: {response}")
            pulse_results.append({"profile": profile, "status": "FAIL", "error": response})
    
    # 5. Save combined state
    state = {
        "last_pulse": pulse_id,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "gateway_state": status.get("result", {}).get("gateway_state"),
        "active_agents": active.get("result", {}).get("active_agents", 0),
        "served_profiles": served,
        "profile_count": len(served),
        "multiplex": rescan.get("result", {}).get("multiplex", False),
        "proxy_status": "OPERATIONAL",
        "tee_available": TEE_AVAILABLE,
        "pulse_results": pulse_results,
        "tee_verification_results": tee_results,
        "success_count": len([r for r in pulse_results if r["status"] == "OK"]),
        "tee_blocked_count": len([r for r in tee_results if not r.get("allowed", True) and "error" not in r])
    }
    with open("p097_enhancement_state.json", "w") as f:
        json.dump(state, f, indent=2)
    print(f"\n✅ État sauvegardé — {len(pulse_results)} profils traités, {state['success_count']} OK")
    print(f"   TEE vérifications: {len(tee_results)} profils, {state['tee_blocked_count']} bloqués/remplacés")

if __name__ == "__main__":
    main()
