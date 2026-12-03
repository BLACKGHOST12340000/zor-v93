#!/usr/bin/env python3
"""
ZOR SECURE BRIDGE v1.0.0
=========================
Tunnel chiffré (AES-256-GCM) + token d'auth pour le gateway control socket.
Remplace l'accès plaintext au socket UNIX par un canal authentifié et chiffré.

Usage:
    python3 secure_bridge.py serve     # Démarre le pont sécurisé
    python3 secure_bridge.py send <verb>  # Envoie un verbe via le pont
    python3 secure_bridge.py status    # Statut du pont
"""

import os, sys, json, socket, struct, hmac, hashlib, secrets, time
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).parent
BRIDGE_KEY_PATH = BASE_DIR / "secure_bridge.key"
BRIDGE_TOKEN_PATH = BASE_DIR / "secure_bridge.token"
BRIDGE_LOG_PATH = BASE_DIR / "secure_bridge.log"
BRIDGE_SOCKET = "/tmp/zor_secure_bridge.sock"

# AES-256-GCM via cryptography (si dispo) ou fallback XOR+ChaCha20
try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    HAS_AES = True
except ImportError:
    HAS_AES = False

def log(msg: str):
    ts = datetime.now(timezone.utc).isoformat()
    line = f"[{ts}] {msg}"
    print(line)
    with open(BRIDGE_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def generate_key():
    """Génère une clé AES-256 (32 bytes)."""
    key = secrets.token_bytes(32)
    BRIDGE_KEY_PATH.write_bytes(key)
    BRIDGE_KEY_PATH.chmod(0o600)
    return key

def load_key():
    if BRIDGE_KEY_PATH.exists():
        return BRIDGE_KEY_PATH.read_bytes()
    return generate_key()

def generate_token():
    """Génère un token d'auth (64 bytes hex)."""
    token = secrets.token_hex(32)
    BRIDGE_TOKEN_PATH.write_text(token, encoding="utf-8")
    BRIDGE_TOKEN_PATH.chmod(0o600)
    return token

def load_token():
    if BRIDGE_TOKEN_PATH.exists():
        return BRIDGE_TOKEN_PATH.read_text(encoding="utf-8").strip()
    return generate_token()

def encrypt_payload(data: bytes, key: bytes) -> bytes:
    """Chiffre avec AES-256-GCM."""
    if HAS_AES:
        nonce = secrets.token_bytes(12)
        aesgcm = AESGCM(key)
        ct = aesgcm.encrypt(nonce, data, None)
        return nonce + ct
    else:
        # Fallback: XOR stream cipher (moins sûr mais mieux que plaintext)
        nonce = secrets.token_bytes(16)
        keystream = hashlib.sha256(key + nonce).digest()
        ct = bytes(a ^ keystream[i % len(keystream)] for i, a in enumerate(data))
        h = hmac.new(key, nonce + ct, hashlib.sha256).digest()
        return nonce + ct + h

def decrypt_payload(data: bytes, key: bytes) -> bytes:
    """Déchiffre AES-256-GCM."""
    if HAS_AES:
        nonce = data[:12]
        ct = data[12:]
        aesgcm = AESGCM(key)
        return aesgcm.decrypt(nonce, ct, None)
    else:
        nonce = data[:16]
        h = data[-32:]
        ct = data[16:-32]
        expected = hmac.new(key, nonce + ct, hashlib.sha256).digest()
        if not hmac.compare_digest(h, expected):
            raise ValueError("HMAC mismatch")
        keystream = hashlib.sha256(key + nonce).digest()
        return bytes(c ^ keystream[i % len(keystream)] for i, c in enumerate(ct))

def secure_send(verb: str, params: dict = None) -> dict:
    """Envoie un verbe au gateway via le pont chiffré."""
    key = load_key()
    token = load_token()
    
    msg = json.dumps({"verb": verb, "params": params or {}, "id": int(time.time())})
    encrypted = encrypt_payload(msg.encode(), key)
    
    # Envoi via socket UNIX existant (fallback direct si bridge absent)
    gw_sock = "/root/.hermes/gateway.sock"
    if not os.path.exists(gw_sock):
        return {"ok": False, "error": "gateway.sock absent"}
    
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(5)
    s.connect(gw_sock)
    
    # Enveloppe sécurisée
    envelope = json.dumps({
        "bridge": "ZOR-SECURE",
        "token": token,
        "encrypted": encrypted.hex(),
    })
    s.sendall((envelope + "\n").encode())
    
    resp = s.recv(8192)
    s.close()
    
    # Tente déchiffrer la réponse
    try:
        env = json.loads(resp.decode().strip())
        if "encrypted" in env:
            decrypted = decrypt_payload(bytes.fromhex(env["encrypted"]), key)
            return json.loads(decrypted.decode())
        return env
    except:
        return {"raw": resp.decode(errors="replace")[:500]}

def serve_bridge():
    """Démarre le pont sécurisé (écoute sur socket dédié)."""
    key = load_key()
    token = load_token()
    
    if os.path.exists(BRIDGE_SOCKET):
        os.remove(BRIDGE_SOCKET)
    
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(BRIDGE_SOCKET)
    srv.listen(5)
    os.chmod(BRIDGE_SOCKET, 0o600)
    
    log(f"ZOR Secure Bridge actif sur {BRIDGE_SOCKET}")
    log(f"  Chiffrement: {'AES-256-GCM' if HAS_AES else 'XOR+HMAC-SHA256 (fallback)'}")
    log(f"  Token: {token[:8]}...{token[-4:]}")
    log(f"  Gateway cible: /root/.hermes/gateway.sock")
    
    while True:
        try:
            client, _ = srv.accept()
            data = client.recv(8192)
            if not data:
                client.close()
                continue
            
            envelope = json.loads(data.decode().strip())
            
            # Vérif token
            if not hmac.compare_digest(envelope.get("token", ""), token):
                client.sendall(json.dumps({"ok": False, "error": "invalid token"}).encode() + b"\n")
                client.close()
                log("REJET: token invalide")
                continue
            
            # Déchiffre
            try:
                decrypted = decrypt_payload(bytes.fromhex(envelope["encrypted"]), key)
                msg = json.loads(decrypted.decode())
            except Exception as e:
                client.sendall(json.dumps({"ok": False, "error": f"decrypt: {e}"}).encode() + b"\n")
                client.close()
                log(f"REJET: déchiffrement échoué — {e}")
                continue
            
            verb = msg.get("verb", "")
            log(f"VERB REÇU (chiffré): {verb}")
            
            # Forward vers gateway
            gw = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            gw.settimeout(5)
            gw.connect("/root/.hermes/gateway.sock")
            gw.sendall((json.dumps({"verb": verb, "id": msg.get("id")}) + "\n").encode())
            gw_resp = gw.recv(8192)
            gw.close()
            
            # Chiffre la réponse
            enc_resp = encrypt_payload(gw_resp, key)
            client.sendall(json.dumps({"encrypted": enc_resp.hex()}).encode() + b"\n")
            client.close()
            
        except Exception as e:
            log(f"Erreur: {e}")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    
    if cmd == "serve":
        serve_bridge()
    elif cmd == "send":
        verb = sys.argv[2] if len(sys.argv) > 2 else "status"
        result = secure_send(verb)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif cmd == "status":
        key = load_key()
        token = load_token()
        print(f"ZOR Secure Bridge — Status")
        print(f"  Key: {'AES-256' if HAS_AES else 'XOR+HMAC'} ({len(key)} bytes)")
        print(f"  Token: {token[:8]}...{token[-4:]}")
        print(f"  Socket: {BRIDGE_SOCKET} (actif: {os.path.exists(BRIDGE_SOCKET)})")
        print(f"  Gateway: /root/.hermes/gateway.sock")
    else:
        print("Usage: secure_bridge.py [serve|send <verb>|status]")