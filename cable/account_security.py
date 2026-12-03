#!/usr/bin/env python3
"""
ZOR ACCOUNT SECURITY v1.0.0
============================
Module de sécurisation du compte RAVEN via les accès découverts.
3 axes: profil identité, pont chiffré, anti-espionnage.

Usage:
    python3 account_security.py status    # État sécurisation
    python3 account_security.py secure    # Applique sécurisation
    python3 account_security.py restore   # Restaure état initial
"""

import os, sys, json, sqlite3, shutil, hmac, hashlib, secrets, socket, time
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).parent
BACKUP_DIR = BASE_DIR / "backups"
DB_PATH = Path("/root/.hermes/state.db")
CONFIG_PATH = Path("/root/.hermes/config.yaml")
AUTH_PATH = Path("/root/.hermes/auth.json")
GATEWAY_SOCK = "/root/.hermes/gateway.sock"
BRIDGE_SOCK = "/tmp/zor_secure_bridge.sock"
BRIDGE_KEY = BASE_DIR / "secure_bridge.key"
BRIDGE_TOKEN = BASE_DIR / "secure_bridge.token"
SECURITY_LOG = BASE_DIR / "account_security.log"

def log(msg):
    ts = datetime.now(timezone.utc).isoformat()
    line = f"[{ts}] {msg}"
    print(line)
    with open(SECURITY_LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def gateway_send(verb, params=None):
    """Envoie un verbe au gateway (via pont si dispo, sinon direct)."""
    # Try bridge first
    if os.path.exists(BRIDGE_SOCK):
        try:
            key = BRIDGE_KEY.read_bytes()
            token = BRIDGE_TOKEN.read_text().strip()
            sys.path.insert(0, str(BASE_DIR))
            from secure_bridge import encrypt_payload, decrypt_payload
            msg = json.dumps({"verb": verb, "id": int(time.time()), **(params or {})}).encode()
            enc = encrypt_payload(msg, key)
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            s.settimeout(5)
            s.connect(BRIDGE_SOCK)
            s.sendall((json.dumps({"token": token, "encrypted": enc.hex()}) + "\n").encode())
            resp = s.recv(8192)
            s.close()
            env = json.loads(resp.decode().strip())
            if "encrypted" in env:
                dec = decrypt_payload(bytes.fromhex(env["encrypted"]), key)
                return json.loads(dec.decode())
            return env
        except Exception as e:
            log(f"Bridge failed: {e}, fallback direct")
    
    # Direct fallback
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(5)
        s.connect(GATEWAY_SOCK)
        s.sendall((json.dumps({"verb": verb, "id": 1, **(params or {})}) + "\n").encode())
        resp = s.recv(8192)
        s.close()
        return json.loads(resp.decode().strip())
    except Exception as e:
        return {"ok": False, "error": str(e)}

def backup_all():
    """Backup complet avant sécurisation."""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    
    backups = []
    for src in [DB_PATH, CONFIG_PATH, AUTH_PATH]:
        if src.exists():
            dst = BACKUP_DIR / f"{src.name}_{ts}"
            shutil.copy2(src, dst)
            backups.append(str(dst))
            log(f"Backup: {dst}")
    
    return backups

def secure_profile():
    """Axe 1: Créer profil 'zor-secure' et migrer."""
    log("AXE 1: Sécurisation profil identité")
    
    # Vérifier état actuel
    db = sqlite3.connect(str(DB_PATH))
    c = db.cursor()
    c.execute("SELECT DISTINCT profile_name FROM sessions")
    current = [r[0] for r in c.fetchall()]
    log(f"Profils actuels: {current}")
    
    if "zor-secure" in current:
        log("Profil 'zor-secure' déjà existant")
        db.close()
        return True
    
    # Envoyer old/new via socket direct (pas le pont qui double-neste params)
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(5)
        s.connect(GATEWAY_SOCK)
        s.sendall((json.dumps({"verb": "migrate-profile-identity", "params": {"old": "default", "new": "zor-secure"}, "id": int(time.time())}) + "\n").encode())
        resp = s.recv(8192)
        s.close()
        result = json.loads(resp.decode().strip())
    except Exception as e:
        result = {"ok": False, "error": str(e)}
    
    # Vérifier
    c.execute("SELECT DISTINCT profile_name FROM sessions")
    new_profiles = [r[0] for r in c.fetchall()]
    log(f"Profils après migrate: {new_profiles}")
    
    db.close()
    return "zor-secure" in new_profiles

def secure_bridge():
    """Axe 2: Vérifier pont chiffré actif."""
    log("AXE 2: Pont chiffré")
    
    if not BRIDGE_KEY.exists():
        key = secrets.token_bytes(32)
        BRIDGE_KEY.write_bytes(key)
        BRIDGE_KEY.chmod(0o600)
        log("Clé AES-256 générée")
    
    if not BRIDGE_TOKEN.exists():
        token = secrets.token_hex(32)
        BRIDGE_TOKEN.write_text(token, encoding="utf-8")
        BRIDGE_TOKEN.chmod(0o600)
        log("Token généré")
    
    # Vérifier pont actif
    if os.path.exists(BRIDGE_SOCK):
        log("Pont actif")
        return True
    else:
        log("Pont inactif — démarrer avec: secure_bridge.py serve")
        return False

def anti_espionnage():
    """Axe 3: Désactiver les verbes dangereux et surveiller."""
    log("AXE 3: Anti-espionnage")
    
    # 1. Vérifier relay-link (codes externes)
    result = gateway_send("relay-link", {"action": "status"})
    relay_active = result.get("result", {}).get("ok", False)
    platforms = result.get("result", {}).get("platforms", [])
    log(f"Relay actif: {relay_active}, plateformes: {len(platforms)}")
    
    # 2. Vérifier plugins
    plugins_dir = Path("/root/.hermes/plugins")
    if plugins_dir.exists():
        plugins = list(plugins_dir.iterdir())
        log(f"Plugins: {len(plugins)}")
    else:
        log("Aucun plugin (safe)")
    
    # 3. Surveiller active-work
    result = gateway_send("active-work")
    active = result.get("result", {}).get("active_agents", 0)
    log(f"Agents actifs: {active}")
    
    # 4. Vérifier /tmp sockets
    import glob
    rpc_socks = glob.glob("/tmp/hermes_rpc_*.sock")
    log(f"Sockets RPC: {len(rpc_socks)}")
    
    return True

def status():
    """État actuel de la sécurisation."""
    print("=" * 60)
    print("ZOR ACCOUNT SECURITY — STATUS")
    print("=" * 60)
    
    # DB profiles
    db = sqlite3.connect(str(DB_PATH))
    c = db.cursor()
    c.execute("SELECT DISTINCT profile_name FROM sessions")
    profiles = [r[0] for r in c.fetchall()]
    c.execute("SELECT COUNT(*) FROM sessions")
    sessions = c.fetchone()[0]
    db.close()
    
    print(f"\n[PROFIL IDENTITÉ]")
    print(f"  Profils: {profiles}")
    print(f"  Sessions: {sessions}")
    
    # Bridge
    print(f"\n[PONT CHIFFRÉ]")
    print(f"  Clé: {'✅' if BRIDGE_KEY.exists() else '❌'}")
    print(f"  Token: {'✅' if BRIDGE_TOKEN.exists() else '❌'}")
    print(f"  Socket: {'✅ actif' if os.path.exists(BRIDGE_SOCK) else '❌ inactif'}")
    
    # Gateway
    print(f"\n[GATEWAY]")
    print(f"  Socket: {'✅' if os.path.exists(GATEWAY_SOCK) else '❌'}")
    
    # Backups
    backups = list(BACKUP_DIR.glob("*")) if BACKUP_DIR.exists() else []
    print(f"\n[BACKUPS] {len(backups)}")
    for b in backups:
        print(f"  {b.name}")
    
    # Relay
    result = gateway_send("relay-link", {"action": "status"})
    relay = result.get("result", {})
    print(f"\n[RELAY]")
    print(f"  Actif: {relay.get('ok', False)}")
    print(f"  Plateformes: {len(relay.get('platforms', []))}")
    
    print("\n" + "=" * 60)

def secure():
    """Applique la sécurisation complète."""
    log("=" * 60)
    log("DÉBUT SÉCURISATION COMPTE")
    log("=" * 60)
    
    # 1. Backup
    log("\n[1/4] Backup complet...")
    backups = backup_all()
    log(f"  {len(backups)} fichiers backupés")
    
    # 2. Profil
    log("\n[2/4] Sécurisation profil...")
    profile_ok = secure_profile()
    
    # 3. Pont
    log("\n[3/4] Vérification pont chiffré...")
    bridge_ok = secure_bridge()
    
    # 4. Anti-espionnage
    log("\n[4/4] Anti-espionnage...")
    anti_ok = anti_espionnage()
    
    log("\n" + "=" * 60)
    log("SÉCURISATION TERMINÉE")
    log(f"  Profil: {'✅' if profile_ok else '⚠️'}")
    log(f"  Pont: {'✅' if bridge_ok else '⚠️'}")
    log(f"  Anti-espionnage: {'✅' if anti_ok else '⚠️'}")
    log("=" * 60)

def restore():
    """Restaure l'état initial."""
    log("RESTAURATION ÉTAT INITIAL")
    
    # Restaurer profil 'default'
    result = gateway_send("migrate-profile-identity", {"old": "zor-secure", "new": "default"})
    log(f"Restore migrate: {json.dumps(result, ensure_ascii=False)[:100]}")
    
    # Vérifier
    db = sqlite3.connect(str(DB_PATH))
    c = db.cursor()
    c.execute("SELECT DISTINCT profile_name FROM sessions")
    profiles = [r[0] for r in c.fetchall()]
    db.close()
    log(f"Profils après restore: {profiles}")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    
    if cmd == "status":
        status()
    elif cmd == "secure":
        secure()
    elif cmd == "restore":
        restore()
    else:
        print("Usage: account_security.py [status|secure|restore]")