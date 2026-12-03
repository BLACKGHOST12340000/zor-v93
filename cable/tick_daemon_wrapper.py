#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wrapper robuste pour tick_daemon.py — ZOR V9.3 P-086.

Fonctionnalités :
- Redémarre automatiquement le daemon s'il meurt
- Log des redémarrages dans tick_daemon_wrapper.log
- Gestion propre des signaux (SIGTERM, SIGINT)
- Évite les doublons (un seul wrapper à la fois)
- Compatible Android/proot (pas de termux-wake-lock requis)

Usage :
    python3 cable/tick_daemon_wrapper.py          # lance le wrapper (foreground)
    python3 cable/tick_daemon_wrapper.py --daemon # lance en arrière-plan (nohup)
    python3 cable/tick_daemon_wrapper.py --stop   # arrête le wrapper
    python3 cable/tick_daemon_wrapper.py --status # affiche le statut
"""

import sys
import os
import time
import signal
import subprocess
import atexit
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parent
DAEMON_SCRIPT = RACINE / "tick_daemon.py"
PID_FILE = RACINE / "tick_daemon_wrapper.pid"
LOG_FILE = RACINE / "tick_daemon_wrapper.log"

# État global
wrapper_pid = os.getpid()
daemon_proc = None
arret_demande = False


def log(msg: str) -> None:
    """Écrit dans le log avec horodatage."""
    ligne = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(ligne)
    try:
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(ligne + "\n")
    except OSError:
        pass


def ecrire_pid() -> bool:
    """Écrit le PID du wrapper. Retourne False si un autre wrapper tourne."""
    if PID_FILE.exists():
        try:
            ancien_pid = int(PID_FILE.read_text().strip())
            # Vérifier si le processus existe encore
            os.kill(ancien_pid, 0)
            log(f"Wrapper déjà en cours (PID {ancien_pid}). Abandon.")
            return False
        except (ValueError, OSError, ProcessLookupError):
            # PID invalide ou processus mort, on continue
            pass
    try:
        PID_FILE.write_text(str(wrapper_pid), encoding="utf-8")
        return True
    except OSError as e:
        log(f"Impossible d'écrire le PID : {e}")
        return False


def nettoyer_pid() -> None:
    """Supprime le fichier PID à la sortie."""
    try:
        if PID_FILE.exists():
            PID_FILE.unlink()
    except OSError:
        pass


def arreter_daemon() -> None:
    """Arrête le processus daemon fils proprement."""
    global daemon_proc
    if daemon_proc and daemon_proc.poll() is None:
        log(f"Arrêt du daemon (PID {daemon_proc.pid})...")
        try:
            daemon_proc.terminate()
            daemon_proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            daemon_proc.kill()
            daemon_proc.wait()
        except ProcessLookupError:
            pass
        log("Daemon arrêté.")


def demarrer_daemon() -> subprocess.Popen:
    """Lance tick_daemon.py et retourne le processus."""
    log(f"Démarrage du daemon : {DAEMON_SCRIPT}")
    proc = subprocess.Popen(
        [sys.executable, "-u", str(DAEMON_SCRIPT)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    return proc


def surveiller_daemon(proc: subprocess.Popen) -> int:
    """Surveille la sortie du daemon et attend sa fin. Retourne le code de sortie."""
    try:
        for ligne in proc.stdout:
            ligne = ligne.rstrip()
            if ligne:
                log(f"[DAEMON] {ligne}")
    except (ValueError, OSError):
        pass
    return proc.wait()


def gestionnaire_signal(signum, frame):
    global arret_demande
    log(f"Signal {signum} reçu — arrêt demandé.")
    arret_demande = True
    arreter_daemon()


def boucle_principale() -> int:
    """Boucle : lance daemon, surveille, redémarre si mort (sauf arrêt demandé)."""
    global daemon_proc, arret_demande

    signal.signal(signal.SIGTERM, gestionnaire_signal)
    signal.signal(signal.SIGINT, gestionnaire_signal)

    if not ecrire_pid():
        return 1

    atexit.register(nettoyer_pid)

    log("=== Wrapper tick_daemon démarré ===")

    while not arret_demande:
        daemon_proc = demarrer_daemon()
        code = surveiller_daemon(daemon_proc)

        if arret_demande:
            log("Arrêt demandé — ne pas redémarrer.")
            break

        log(f"Daemon terminé (code {code}) — redémarrage dans 5 secondes...")
        time.sleep(5)

    log("=== Wrapper tick_daemon arrêté ===")
    return 0


def mode_daemon() -> None:
    """Lance le wrapper en arrière-plan (style nohup via subprocess)."""
    # Lancer le wrapper lui-même en arrière-plan détaché
    python_exe = sys.executable
    script = str(Path(__file__).resolve())
    proc = subprocess.Popen(
        [python_exe, script],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
    )
    print(f"Wrapper lancé en arrière-plan (PID {proc.pid}).")
    print(f"Utilisez 'python3 {Path(__file__).name} --status' pour vérifier.")


def arreter_wrapper() -> None:
    """Arrête le wrapper en envoyant SIGTERM à son PID."""
    if not PID_FILE.exists():
        print("Wrapper non trouvé (pas de PID file).")
        return
    try:
        pid = int(PID_FILE.read_text().strip())
        os.kill(pid, signal.SIGTERM)
        print(f"SIGTERM envoyé au wrapper (PID {pid}).")
        # Attendre un peu que le PID file disparaisse
        for _ in range(10):
            if not PID_FILE.exists():
                print("Wrapper arrêté.")
                return
            time.sleep(0.5)
        print("Wrapper peut encore tourner (PID file persistant).")
    except (ValueError, OSError, ProcessLookupError) as e:
        print(f"Erreur arrêt wrapper : {e}")


def afficher_statut() -> None:
    """Affiche le statut du wrapper et du daemon."""
    wrapper_ok = False
    daemon_ok = False

    if PID_FILE.exists():
        try:
            pid = int(PID_FILE.read_text().strip())
            os.kill(pid, 0)
            wrapper_ok = True
            print(f"Wrapper : EN COURS (PID {pid})")
        except (ValueError, OSError, ProcessLookupError):
            print("Wrapper : PID file présent mais processus mort")

    # Vérifier daemon
    try:
        res = subprocess.run(["pgrep", "-f", "tick_daemon.py"],
                           capture_output=True, text=True, timeout=3)
        pids = [p for p in res.stdout.strip().splitlines() if p]
        if pids:
            daemon_ok = True
            print(f"Daemon  : EN COURS (PIDs: {', '.join(pids)})")
        else:
            print("Daemon  : ARRÊTÉ")
    except (FileNotFoundError, subprocess.TimeoutExpired):
        print("Daemon  : Impossible de vérifier (pgrep indisponible)")

    if not wrapper_ok and not daemon_ok:
        print("\nAucun processus ZOR P-086 détecté.")

    # Afficher compteur
    compteur_file = RACINE / "tick_counter.json"
    if compteur_file.exists():
        try:
            import json
            data = json.loads(compteur_file.read_text(encoding="utf-8"))
            print(f"Cycles cumulés : {data.get('total_cycles', 0)}")
            print(f"Dernier run    : {data.get('last_run', 'inconnu')}")
        except (json.JSONDecodeError, OSError):
            pass


if __name__ == "__main__":
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "--daemon":
            mode_daemon()
        elif cmd == "--stop":
            arreter_wrapper()
        elif cmd == "--status":
            afficher_statut()
        else:
            print("Usage: python3 tick_daemon_wrapper.py [--daemon|--stop|--status]")
            sys.exit(1)
    else:
        sys.exit(boucle_principale())