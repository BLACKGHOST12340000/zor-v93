#!/usr/bin/env python3
"""
ZOR MESH SCANNER v1.0.0
========================
Scanne l'environnement à la recherche de nœuds, endpoints Mesh,
et réseaux interconnectés avec le système ZOR.

Usage:
    python3 mesh_scanner.py                    # Scan complet
    python3 mesh_scanner.py --deep             # Scan profond (slow)
    python3 mesh_scanner.py --network 10.0.0.0/24  # Scan subnet
"""

import os, sys, json, time, socket, struct, subprocess, threading, argparse
from pathlib import Path
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_DIR = Path(__file__).parent
MESH_DB_PATH = BASE_DIR / "mesh_nodes.db"
MESH_LOG_PATH = BASE_DIR / "mesh_scanner.log"
MESH_REPORT_PATH = BASE_DIR / "mesh_report.json"

# Known ZOR endpoints (from system)
KNOWN_ZOR_ENDPOINTS = [
    {"host": "127.0.0.1", "port": 8000, "service": "zor-local-api", "type": "internal"},
    {"host": "127.0.0.1", "port": 3000, "service": "zor-dashboard", "type": "internal"},
    {"host": "127.0.0.1", "port": 5432, "service": "zor-postgres", "type": "internal"},
]

# Common Mesh/distributed ports
MESH_PORTS = [
    22, 80, 443, 3000, 5000, 8000, 8080, 8443,
    6443,      # Kubernetes API
    2379, 2380, # etcd
    5432,      # PostgreSQL
    6379,      # Redis
    9090,      # Prometheus
    9093,      # Alertmanager
    3478,      # WebRTC/STUN
    5349,      # WebRTC/TURN
    7946,      # Serf (HashiCorp)
    4001, 4002, # IPFS
    8472,      # Flannel VXLAN
    10250,     # Kubelet
    10255,     # Kubelet read-only
    11211,     # Memcached
    25565,     # Minecraft (mesh game)
    33437,     # WireGuard
    51820,     # WireGuard
]

def log(msg: str):
    ts = datetime.now(timezone.utc).isoformat()
    line = f"[{ts}] {msg}"
    print(line)
    with open(MESH_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

def get_network_range(local_ip: str) -> str:
    """Déduit le subnet /24 depuis l'IP locale."""
    parts = local_ip.split(".")
    return f"{parts[0]}.{parts[1]}.{parts[2]}.0/24"

def scan_port(host: str, port: int, timeout: float = 1.0) -> dict:
    """Scan un port spécifique."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        if result == 0:
            # Try to get banner
            banner = ""
            try:
                sock2 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock2.settimeout(1.0)
                sock2.connect((host, port))
                banner = sock2.recv(1024).decode("utf-8", errors="replace").strip()
                sock2.close()
            except:
                pass
            return {"host": host, "port": port, "open": True, "banner": banner}
        return {"host": host, "port": port, "open": False}
    except:
        return {"host": host, "port": port, "open": False}

def scan_host(host: str, ports: list = None) -> list:
    """Scan un host sur une liste de ports."""
    if ports is None:
        ports = MESH_PORTS
    results = []
    with ThreadPoolExecutor(max_workers=20) as executor:
        futures = {executor.submit(scan_port, host, p): p for p in ports}
        for future in as_completed(futures):
            res = future.result()
            if res["open"]:
                results.append(res)
    return results

def discover_hosts(subnet: str) -> list:
    """Découvre les hosts actifs sur un subnet."""
    # Parse subnet
    parts = subnet.split("/")[0].split(".")
    prefix = f"{parts[0]}.{parts[1]}.{parts[2]}"
    
    active = []
    def ping_host(ip):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(0.3)
            # Try common ports
            for port in [80, 443, 22, 8000, 8080]:
                if sock.connect_ex((ip, port)) == 0:
                    active.append(ip)
                    return
            sock.close()
        except:
            pass
    
    with ThreadPoolExecutor(max_workers=50) as executor:
        futures = [executor.submit(ping_host, f"{prefix}.{i}") for i in range(1, 255)]
        for f in as_completed(futures):
            pass
    
    return sorted(set(active), key=lambda x: int(x.split(".")[-1]))

def check_zor_endpoints() -> list:
    """Vérifie les endpoints ZOR connus."""
    results = []
    for ep in KNOWN_ZOR_ENDPOINTS:
        res = scan_port(ep["host"], ep["port"])
        res["service"] = ep["service"]
        res["type"] = ep["type"]
        results.append(res)
    return results

def check_external_mesh() -> list:
    """Vérifie les endpoints Mesh externes connus."""
    mesh_endpoints = [
        ("api.quran.com", 443),
        ("raw.githubusercontent.com", 443),
        ("openrouter.ai", 443),
        ("api.groq.com", 443),
        ("api.deepseek.com", 443),
    ]
    results = []
    for host, port in mesh_endpoints:
        res = scan_port(host, port, timeout=3.0)
        res["mesh"] = True
        results.append(res)
    return results

def check_environment() -> dict:
    """Audit de l'environnement local."""
    env = {
        "hostname": socket.gethostname(),
        "local_ip": get_local_ip(),
        "network": get_network_range(get_local_ip()),
        "dns": [],
        "routes": [],
        "pid": os.getpid(),
        "python": sys.version,
        "platform": sys.platform,
    }
    
    # DNS
    try:
        with open("/etc/resolv.conf") as f:
            for line in f:
                if line.startswith("nameserver"):
                    env["dns"].append(line.split()[1])
    except:
        pass
    
    # Routes
    try:
        with open("/proc/net/route") as f:
            for line in f.readlines()[1:]:
                parts = line.strip().split("\t")
                if len(parts) >= 3:
                    dest = socket.inet_ntoa(struct.pack("<L", int(parts[1], 16)))
                    gw = socket.inet_ntoa(struct.pack("<L", int(parts[2], 16)))
                    env["routes"].append({"iface": parts[0], "dest": dest, "gateway": gw})
    except:
        pass
    
    return env

def check_zor_processes() -> list:
    """Liste les processus ZOR actifs."""
    zor_procs = []
    try:
        result = subprocess.run(["ps", "aux"], capture_output=True, text=True, timeout=5)
        for line in result.stdout.split("\n")[1:]:
            if any(kw in line.lower() for kw in ["zor", "genome", "transmitter", "cascade", "pipeline", "rag", "guardian"]):
                parts = line.split(None, 10)
                if len(parts) >= 11:
                    zor_procs.append({
                        "user": parts[0],
                        "pid": parts[1],
                        "cpu": parts[2],
                        "mem": parts[3],
                        "command": parts[10][:100],
                    })
    except:
        pass
    return zor_procs

def check_hermes_nodes() -> list:
    """Détecte les nœuds Hermes/connecteurs actifs."""
    nodes = []
    
    # Check Hermes extensions
    hermes_paths = [
        Path.home() / ".hermes",
        Path("/root/.hermes"),
    ]
    
    for hpath in hermes_paths:
        if hpath.exists():
            # Extensions
            ext_dir = hpath / "extensions"
            if ext_dir.exists():
                for item in ext_dir.iterdir():
                    nodes.append({"type": "hermes_extension", "name": item.name, "path": str(item)})
            
            # Plugins
            plug_dir = hpath / "plugins"
            if plug_dir.exists():
                for item in plug_dir.iterdir():
                    nodes.append({"type": "hermes_plugin", "name": item.name, "path": str(item)})
            
            # Skills
            skills_dir = hpath / "skills"
            if skills_dir.exists():
                skill_count = sum(1 for _ in skills_dir.rglob("SKILL.md"))
                nodes.append({"type": "hermes_skills", "count": skill_count})
    
    # Check for MCP servers / connectors
    mcp_dirs = [Path("/root/.hermes/mcp"), Path.home() / ".config" / "mcp"]
    for mdir in mcp_dirs:
        if mdir.exists():
            for item in mdir.iterdir():
                nodes.append({"type": "mcp_server", "name": item.name, "path": str(item)})
    
    return nodes

def save_mesh_db(findings: dict):
    """Persiste les nœuds Mesh découverts."""
    import sqlite3
    conn = sqlite3.connect(str(MESH_DB_PATH))
    c = conn.cursor()
    
    c.execute("""CREATE TABLE IF NOT EXISTS mesh_nodes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        scan_time TEXT,
        node_type TEXT,
        host TEXT,
        port INTEGER,
        service TEXT,
        banner TEXT,
        metadata TEXT
    )""")
    
    for finding in findings:
        c.execute(
            "INSERT INTO mesh_nodes (scan_time, node_type, host, port, service, banner, metadata) VALUES (?,?,?,?,?,?,?)",
            (
                finding.get("scan_time", ""),
                finding.get("type", "unknown"),
                finding.get("host", ""),
                finding.get("port", 0),
                finding.get("service", ""),
                finding.get("banner", ""),
                json.dumps(finding, ensure_ascii=False),
            )
        )
    
    conn.commit()
    conn.close()
    log(f"Mesh DB: {len(findings)} nœuds persistés")

def run_full_scan(deep: bool = False, network: str = None):
    """Scan complet Mesh."""
    scan_time = datetime.now(timezone.utc).isoformat()
    log("=" * 60)
    log("ZOR MESH SCANNER — DÉBUT DU SCAN")
    log("=" * 60)
    
    findings = []
    
    # 1. Environnement
    log("[1/6] Audit environnement...")
    env = check_environment()
    log(f"  Host: {env['hostname']} | IP: {env['local_ip']} | Net: {env['network']}")
    log(f"  DNS: {env['dns']}")
    
    # 2. Processus ZOR
    log("[2/6] Processus ZOR actifs...")
    zor_procs = check_zor_processes()
    for p in zor_procs:
        log(f"  PID {p['pid']}: {p['command']}")
    if not zor_procs:
        log("  Aucun processus ZOR actif")
    
    # 3. Endpoints ZOR locaux
    log("[3/6] Endpoints ZOR locaux...")
    zor_eps = check_zor_endpoints()
    for ep in zor_eps:
        status = "✅ OPEN" if ep["open"] else "❌ CLOSED"
        log(f"  {ep['host']}:{ep['port']} ({ep['service']}) — {status}")
        if ep["open"]:
            findings.append({"scan_time": scan_time, "type": "zor_endpoint", **ep})
    
    # 4. Nœuds Hermes
    log("[4/6] Nœuds Hermes/connecteurs...")
    hermes_nodes = check_hermes_nodes()
    for node in hermes_nodes:
        log(f"  {node['type']}: {node.get('name', node.get('count', '?'))}")
        findings.append({"scan_time": scan_time, "type": "hermes_node", **node})
    
    # 5. Scan réseau local
    log("[5/6] Scan réseau local...")
    target_net = network or env["network"]
    log(f"  Subnet: {target_net}")
    active_hosts = discover_hosts(target_net)
    log(f"  Hosts actifs: {active_hosts}")
    
    for host in active_hosts:
        if host == env["local_ip"]:
            continue
        log(f"  Scan {host}...")
        open_ports = scan_host(host)
        for p in open_ports:
            log(f"    {host}:{p['port']} — {p['banner'][:50]}")
            findings.append({"scan_time": scan_time, "type": "network_node", **p})
    
    # 6. Mesh externes
    log("[6/6] Endpoints Mesh externes...")
    mesh_ext = check_external_mesh()
    for ep in mesh_ext:
        status = "✅" if ep["open"] else "❌"
        log(f"  {ep['host']}:{ep['port']} — {status}")
        if ep["open"]:
            findings.append({"scan_time": scan_time, "type": "mesh_external", **ep})
    
    # Deep scan
    if deep:
        log("[DEEP] Scan profond des ports étendus...")
        for host in active_hosts:
            if host == env["local_ip"]:
                continue
            extended_ports = list(range(1, 1025)) + [3000, 5000, 8000, 8080, 8443, 9090]
            open_ports = scan_host(host, extended_ports)
            for p in open_ports:
                log(f"  [DEEP] {host}:{p['port']}")
                findings.append({"scan_time": scan_time, "type": "deep_node", **p})
    
    # Persist
    save_mesh_db(findings)
    
    # Report
    report = {
        "scan_time": scan_time,
        "environment": env,
        "zor_processes": zor_procs,
        "zor_endpoints": [e for e in zor_eps if e["open"]],
        "hermes_nodes": hermes_nodes,
        "network_hosts": active_hosts,
        "mesh_external": [e for e in mesh_ext if e["open"]],
        "total_findings": len(findings),
        "findings": findings,
    }
    
    with open(MESH_REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    log("=" * 60)
    log(f"SCAN TERMINÉ — {len(findings)} nœuds trouvés")
    log(f"  Rapport: {MESH_REPORT_PATH}")
    log(f"  DB: {MESH_DB_PATH}")
    log("=" * 60)
    
    return report

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ZOR Mesh Scanner")
    parser.add_argument("--deep", action="store_true", help="Scan profond")
    parser.add_argument("--network", type=str, help="Subnet à scanner (ex: 10.0.0.0/24)")
    args = parser.parse_args()
    
    report = run_full_scan(deep=args.deep, network=args.network)
    
    print(f"\n{'='*60}")
    print(f"NŒUDS MESH TROUVÉS: {report['total_findings']}")
    print(f"{'='*60}")
    for f in report["findings"]:
        icon = "🌐" if f["type"] == "network_node" else "🔧" if f["type"] == "zor_endpoint" else "📡" if f["type"] == "mesh_external" else "⚙️"
        print(f"  {icon} {f['type']:15s} {f.get('host','?'):16s}:{f.get('port','?')} {f.get('service', f.get('banner',''))[:40]}")