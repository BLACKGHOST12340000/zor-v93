#!/usr/bin/env python3
"""
ZOR ACCESS AUDIT v1.0.0
========================
Audit minutieux des accès entrants/sortants de l'infrastructure Hermes.
Cherche les "portes" : ports exposés, connexions établies, egress caché,
webhooks, MCP, cron, permissions de secrets, variables d'env leak.

Usage:
    python3 access_audit.py            # Audit complet
    python3 access_audit.py --json     # Sortie JSON seule
"""

import os, sys, json, socket, struct, subprocess, argparse, re, stat
from pathlib import Path
from datetime import datetime, timezone

HERMES_HOME = Path(os.environ.get("HERMES_HOME", "/root/.hermes"))
REPORT_PATH = Path(__file__).parent / "access_audit_report.json"

# Ports "sensibles" à surveiller en écoute
SENSITIVE_LISTEN = {
    22: "SSH", 23: "Telnet", 80: "HTTP", 443: "HTTPS", 3000: "Dashboard/Node",
    5000: "Flask/Dev", 8000: "API/Dev", 8080: "HTTP-Alt", 8443: "HTTPS-Alt",
    5432: "Postgres", 6379: "Redis", 3389: "RDP", 5900: "VNC",
    9090: "Prometheus", 6443: "K8s-API", 11434: "Ollama",
    1234: "Hermes?/MP", 7860: "Gradio/HF", 8501: "Streamlit",
}

def ts():
    return datetime.now(timezone.utc).isoformat()

def hex_to_ip(h):
    try:
        return socket.inet_ntoa(struct.pack("<L", int(h, 16)))
    except:
        return h

def hex_to_ip_be(h):
    try:
        return socket.inet_ntoa(struct.pack(">L", int(h, 16)))
    except:
        return h

def parse_proc_net(path, is_tcp=True):
    """Parse /proc/net/tcp(tcp6) en connexions structurées."""
    conns = []
    try:
        with open(path) as f:
            lines = f.readlines()[1:]
        for line in lines:
            p = line.split()
            if len(p) < 10:
                continue
            local = p[1]
            rem = p[2]
            state = p[3]
            laddr, lport = local.split(":")
            raddr, rport = rem.split(":")
            conns.append({
                "local": f"{hex_to_ip(laddr)}:{int(lport,16)}",
                "remote": f"{hex_to_ip(raddr)}:{int(rport,16)}",
                "state": state,
                "uid": p[7] if len(p) > 7 else "?",
            })
    except Exception:
        pass
    return conns

TCP_STATES = {
    "01": "ESTABLISHED", "02": "SYN_SENT", "03": "SYN_RECV",
    "04": "FIN_WAIT1", "05": "FIN_WAIT2", "06": "TIME_WAIT",
    "07": "CLOSE", "08": "CLOSE_WAIT", "09": "LAST_ACK",
    "0A": "LISTEN", "0B": "CLOSING"
}

def audit_listening():
    """Portes d'entrée — ports en écoute."""
    listeners = []
    for path in ["/proc/net/tcp", "/proc/net/tcp6"]:
        for c in parse_proc_net(path):
            if c["state"] == "0A":  # LISTEN
                port = int(c["local"].split(":")[1])
                svc = SENSITIVE_LISTEN.get(port, "?")
                listeners.append({"port": port, "addr": c["local"].split(":")[0],
                                  "service": svc, " exposure":
                                  "LOCALHOST" if c["local"].startswith("127.") or c["local"].startswith("0.0.0.0") else "NETWORK"})
    # dédup
    seen = set(); uniq = []
    for l in listeners:
        k = (l["port"], l["addr"])
        if k not in seen:
            seen.add(k); uniq.append(l)
    return uniq

def audit_established():
    """Connexions sortantes/entrantes établies."""
    est = []
    for path in ["/proc/net/tcp", "/proc/net/tcp6"]:
        for c in parse_proc_net(path):
            if c["state"] == "01":  # ESTABLISHED
                est.append(c)
    return est

def audit_egress_dns():
    """Serveurs DNS (chemin de sortie)."""
    dns = []
    try:
        with open("/etc/resolv.conf") as f:
            for line in f:
                if line.startswith("nameserver"):
                    dns.append(line.split()[1])
    except:
        pass
    return dns

def audit_env_leaks():
    """Variables d'environnement sensibles (noms seulement, jamais valeurs)."""
    sensitive_keys = ["KEY", "TOKEN", "SECRET", "PASSWORD", "PASS", "AUTH",
                      "CREDENTIAL", "API", "BEARER", "PRIVATE"]
    leaks = []
    for k in os.environ:
        if any(s in k.upper() for s in sensitive_keys):
            leaks.append(k)  # NOM uniquement, valeur jamais exposée
    return sorted(leaks)

def audit_secret_permissions():
    """Permissions des fichiers de secrets."""
    results = []
    candidates = [
        HERMES_HOME / ".env",
        HERMES_HOME / "auth.json",
        HERMES_HOME / "config.yaml",
        Path("/mnt/android/hermes-workspace/zor-reeducation/cable/api_keys.json"),
    ]
    for f in candidates:
        if f.exists():
            try:
                st = f.stat()
                mode = oct(st.st_mode & 0o777)
                world_readable = bool(st.st_mode & stat.S_IROTH)
                results.append({
                    "file": str(f),
                    "mode": mode,
                    "world_readable": world_readable,
                    "size": st.st_size,
                    "risk": "HIGH" if world_readable else "OK",
                })
            except Exception as e:
                results.append({"file": str(f), "error": str(e)})
    return results

def audit_mcp_servers():
    """Serveurs MCP (portes d'outils)."""
    servers = []
    for base in [HERMES_HOME / "mcp", Path.home() / ".config" / "mcp"]:
        if base.exists():
            for item in base.iterdir():
                servers.append({"name": item.name, "path": str(item)})
    # config.yaml mcp section
    cfg = HERMES_HOME / "config.yaml"
    if cfg.exists():
        try:
            txt = cfg.read_text(encoding="utf-8", errors="replace")
            if "mcp" in txt.lower():
                servers.append({"name": "config.yaml:mcp_section", "path": str(cfg)})
        except:
            pass
    return servers

def audit_webhooks_cron():
    """Webhooks et cron (portes d'événements entrants)."""
    items = []
    # Webhooks
    wh_dirs = [HERMES_HOME / "webhooks", HERMES_HOME / "triggers"]
    for d in wh_dirs:
        if d.exists():
            for item in d.iterdir():
                items.append({"type": "webhook", "name": item.name})
    # Cron
    cron_file = HERMES_HOME / "cron" / "jobs.json"
    if cron_file.exists():
        try:
            data = json.loads(cron_file.read_text(encoding="utf-8"))
            for job in data.get("jobs", []):
                items.append({"type": "cron", "name": job.get("name", "?"),
                              "enabled": job.get("enabled", "?")})
        except:
            pass
    return items

def audit_messaging_gateways():
    """Plateformes de messagerie connectées (canaux entrants)."""
    channels = []
    cfg = HERMES_HOME / "config.yaml"
    if cfg.exists():
        try:
            txt = cfg.read_text(encoding="utf-8", errors="replace").lower()
            for plat in ["telegram", "discord", "slack", "whatsapp", "signal",
                         "matrix", "imessage", "teams", "email", "twilio"]:
                if plat in txt:
                    channels.append(plat)
        except:
            pass
    return channels

def audit_world_writable():
    """Fichiers world-writable dans le workspace ZOR (risque d'injection)."""
    risky = []
    ws = Path("/mnt/android/hermes-workspace/zor-reeducation")
    if ws.exists():
        for root, dirs, files in os.walk(ws):
            # limite la profondeur
            if root.count(os.sep) - ws.as_posix().count(os.sep) > 3:
                dirs[:] = []
                continue
            for fn in files:
                fp = Path(root) / fn
                try:
                    if fp.stat().st_mode & stat.S_IWOTH:
                        risky.append(str(fp))
                except:
                    pass
    return risky[:50]

def audit_proc_injection():
    """Processus suspects (reverse shells, netcat, listeners)."""
    suspicious = []
    patterns = ["nc ", "netcat", "ncat", "socat", "/dev/tcp", "bash -i",
                "python -c", "perl -e", "ruby -e", "php -r", "telnet"]
    try:
        result = subprocess.run(["ps", "aux"], capture_output=True, text=True, timeout=5)
        for line in result.stdout.split("\n")[1:]:
            low = line.lower()
            for pat in patterns:
                if pat in low and "grep" not in low:
                    parts = line.split(None, 10)
                    suspicious.append({
                        "pid": parts[1] if len(parts) > 1 else "?",
                        "cmd": parts[10][:120] if len(parts) > 10 else line[:120],
                        "pattern": pat,
                    })
                    break
    except:
        pass
    return suspicious

def run():
    report = {
        "audit_time": ts(),
        "hermes_home": str(HERMES_HOME),
        "listening_ports": audit_listening(),
        "established_connections": audit_established(),
        "dns_egress": audit_egress_dns(),
        "env_secret_names": audit_env_leaks(),
        "secret_permissions": audit_secret_permissions(),
        "mcp_servers": audit_mcp_servers(),
        "webhooks_cron": audit_webhooks_cron(),
        "messaging_channels": audit_messaging_gateways(),
        "world_writable": audit_world_writable(),
        "suspicious_processes": audit_proc_injection(),
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    r = run()
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print("=" * 64)
        print("ZOR ACCESS AUDIT — INGRESS / EGRESS / PORTES")
        print("=" * 64)
        print(f"\n[PORTES D'ENTRÉE — LISTENING]")
        for l in r["listening_ports"]:
            print(f"  :{l['port']:5d} {l['service']:15s} {l['addr']:16s} [{l['exposure']}]")
        if not r["listening_ports"]:
            print("  (aucun)")
        print(f"\n[CONNEXIONS ÉTABLIES — EGRESS]")
        for c in r["established_connections"]:
            print(f"  {c['local']:24s} -> {c['remote']:24s} [{TCP_STATES.get(c['state'],c['state'])}]")
        if not r["established_connections"]:
            print("  (aucune)")
        print(f"\n[DNS EGRESS] {r['dns_egress']}")
        print(f"\n[SECRETS ENV (noms)] {r['env_secret_names']}")
        print(f"\n[PERMISSIONS SECRETS]")
        for s in r["secret_permissions"]:
            if "error" in s:
                print(f"  {s['file']}: ERR {s['error']}")
            else:
                flag = "⚠️ WORLD-READABLE" if s["world_readable"] else "✅"
                print(f"  {flag:18s} {s['mode']} {s['file']}")
        print(f"\n[MCP SERVERS] {len(r['mcp_servers'])}")
        for m in r["mcp_servers"]:
            print(f"  {m['name']}")
        print(f"\n[WEBHOOKS / CRON]")
        for w in r["webhooks_cron"]:
            print(f"  {w['type']}: {w['name']} {w.get('enabled','')}")
        print(f"\n[MESSAGING CHANNELS] {r['messaging_channels']}")
        print(f"\n[WORLD-WRITABLE (risque injection)] {len(r['world_writable'])}")
        for f in r["world_writable"][:10]:
            print(f"  {f}")
        print(f"\n[PROCESSUS SUSPECTS] {len(r['suspicious_processes'])}")
        for p in r["suspicious_processes"]:
            print(f"  PID {p['pid']} [{p['pattern']}]: {p['cmd']}")
        print("\n" + "=" * 64)
        print(f"Rapport: {REPORT_PATH}")