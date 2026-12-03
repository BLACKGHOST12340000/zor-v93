#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ZOR Watchdog — Relance automatique des daemons ZOR.
Tourne toutes les 2 minutes via cron.
Démarre genome_transmitter s'il est mort.
"""
import subprocess, sys, os
from pathlib import Path

BASE = Path("/mnt/android/hermes-workspace/zor-reeducation")
PYTHON = sys.executable

def is_running(pattern):
    """Vérifie si un processus tourne."""
    try:
        result = subprocess.run(["ps", "aux"], capture_output=True, text=True, timeout=5)
        for line in result.stdout.split("\n"):
            if pattern in line and "grep" not in line and "watchdog" not in line:
                return True
    except:
        pass
    return False

def start_daemon(script, args="--daemon"):
    """Démarre un daemon en background."""
    cmd = f"cd {BASE} && nohup {PYTHON} {script} {args} > /dev/null 2>&1 &"
    subprocess.run(cmd, shell=True, timeout=5)
    return True

# genome_transmitter uniquement (real_transmitter obsolète)
if not is_running("genome_transmitter"):
    start_daemon("cable/genome_transmitter.py", "--daemon --interval=300")
    print("[WATCHDOG] genome_transmitter redémarré")
else:
    print("[WATCHDOG] genome_transmitter OK")

print("[WATCHDOG] Cycle terminé")