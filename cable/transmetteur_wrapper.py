#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wrapper auto-restart pour transmetteur_p086.py.
ZOR V9.3 — Noyau Al-Haqq.

Surveille le transmetteur daemon et le redémarre s'il meurt.
Compatible cron (toutes les 5 min) pour survie Android sleep.

Usage :
    python3 cable/transmetteur_wrapper.py --daemon    # Lance wrapper en arrière-plan
    python3 cable/transmetteur_wrapper.py --status    # Affiche état wrapper + transmetteur
    python3 cable/transmetteur_wrapper.py --stop      # Arrêt propre wrapper + transmetteur
"""

import sys
import os
import json
import time
import signal
import subprocess
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
CABLE = RACINE / "cable"

WRAPPER_PID_FILE = CABLE / "transmetteur_wrapper.pid"
WRAPPER_LOG_FILE = CABLE / "transmetteur_wrapper.log"
TRANSMISEUR_SCRIPT = CABLE / "transmetteur_p086.py"
TRANSMISEUR_PID_FILE = CABLE / "transmetteur_p086.pid"

arret_demande = False

def log(msg: str) -> None:
    ligne = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [WRAPPER] {msg}"
    print(ligne, flush=True)
    try:
        with WRAPPER_LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(ligne + "\n")
    except OSError:
        pass

def ecrire_pid() -> bool:
    pid = str(os.getpid())
    if WRAPPER_PID_FILE.exists():
        try:
            ancien = int(WRAPPER_PID_FILE.read_text().strip())
            os.kill(ancien, 0)
            log(f"Wrapper déjà en cours (PID {ancien}). Abandon.")
            return False
        except (ValueError, OSError, ProcessLookupError):
            pass
    WRAPPER_PID_FILE.write_text(pid, encoding="utf-8")
    return True

def nettoyer_pid() -> None:
    try:
        if WRAPPER_PID_FILE.exists():
            WRAPPER_PID_FILE.unlink()
    except OSError:
        pass

def transmetteur_est_vivant() -> bool:
    if not TRANSMISEUR_PID_FILE.exists():
        return False
    try:
        pid = int(TRANSMISEUR_PID_FILE.read_text().strip())
        os.kill(pid, 0)
        return True
    except (ValueError, OSError, ProcessLookupError):
        return False

def demarrer_transmetteur() -> subprocess.Popen:
    log("Démarrage transmetteur daemon...")
    # -u = unbuffered pour logs temps réel
    proc = subprocess.Popen(
        [sys.executable, "-u", str(TRANSMISEUR_SCRIPT), "--daemon"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        bufsize=1,  # line-buffered
    )
    # Attendre que le PID file soit créé par le transmetteur (double-fork)
    for _ in range(20):  # max 2 secondes
        if TRANSMISEUR_PID_FILE.exists():
            try:
                pid = int(TRANSMISEUR_PID_FILE.read_text().strip())
                os.kill(pid, 0)
                log(f"Transmetteur daemon démarré (PID {pid})")
                return proc
            except (ValueError, OSError, ProcessLookupError):
                pass
        time.sleep(0.1)
    log("Avertissement : PID file transmetteur non créé dans les 2s")
    return proc

def arreter_transmetteur() -> None:
    if not TRANSMISEUR_PID_FILE.exists():
        return
    try:
        pid = int(TRANSMISEUR_PID_FILE.read_text().strip())
        os.kill(pid, signal.SIGTERM)
        log(f"SIGTERM envoyé au transmetteur (PID {pid})")
        for _ in range(10):
            if not TRANSMISEUR_PID_FILE.exists():
                log("Transmetteur arrêté.")
                return
            time.sleep(0.5)
        # Force kill si encore là
        try:
            os.kill(pid, signal.SIGKILL)
            log(f"SIGKILL forcé sur transmetteur (PID {pid})")
        except (OSError, ProcessLookupError):
            pass
    except (ValueError, OSError, ProcessLookupError):
        pass

def surveiller_sortie_transmetteur(proc: subprocess.Popen) -> None:
    """Lit stdout du transmetteur et loggue dans wrapper log."""
    try:
        for ligne in proc.stdout:
            if not ligne:
                break
            ligne = ligne.rstrip()
            if ligne:
                log(f"[TRANSMETTEUR] {ligne}")
    except (ValueError, OSError):
        pass

def boucle_wrapper() -> None:
    global arret_demande
    
    if not ecrire_pid():
        return
    
    import atexit
    atexit.register(nettoyer_pid)
    
    # Gestion signaux
    def gestionnaire(signum, frame):
        global arret_demande
        arret_demande = True
        log(f"Signal {signum} reçu — arrêt wrapper demandé.")
    signal.signal(signal.SIGTERM, gestionnaire)
    signal.signal(signal.SIGINT, gestionnaire)
    
    log("=" * 70)
    log("DÉMARRAGE WRAPPER TRANSMETTEUR P-086")
    log("Mode : auto-restart + surveillance (via PID file)")
    log("Intervalle vérification : 10s")
    log("=" * 70)
    
    transmetteur_deja_demarre = False
    
    while not arret_demande:
        # 1. Vérifier si transmetteur vivant via PID file
        if not transmetteur_est_vivant():
            log("Transmetteur mort ou absent — démarrage...")
            # Lancer transmetteur --daemon (se termine immédiatement après fork)
            subprocess.run(
                [sys.executable, "-u", str(TRANSMISEUR_SCRIPT), "--daemon"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            # Attendre que PID file soit créé
            for _ in range(20):
                if transmetteur_est_vivant():
                    pid = int(TRANSMISEUR_PID_FILE.read_text().strip())
                    log(f"Transmetteur daemon démarré (PID {pid})")
                    break
                time.sleep(0.1)
            else:
                log("Avertissement : PID file transmetteur non créé dans les 2s")
            transmetteur_deja_demarre = True
        elif not transmetteur_deja_demarre:
            # Premier tour : transmetteur déjà là
            pid = int(TRANSMISEUR_PID_FILE.read_text().strip())
            log(f"Transmetteur déjà en cours (PID {pid})")
            transmetteur_deja_demarre = True
        
        # Attente 10s avec interruption
        for _ in range(10):
            if arret_demande:
                break
            time.sleep(1)
    
    # Arrêt propre
    log("Arrêt wrapper — arrêt transmetteur...")
    arreter_transmetteur()
    
    log("=" * 70)
    log("WRAPPER TRANSMETTEUR ARRÊTÉ PROPREMENT")
    log("=" * 70)

def mode_status() -> None:
    print("=" * 70)
    print("ÉTAT WRAPPER TRANSMETTEUR P-086")
    print("=" * 70)
    
    # Wrapper PID
    if WRAPPER_PID_FILE.exists():
        try:
            pid = int(WRAPPER_PID_FILE.read_text().strip())
            os.kill(pid, 0)
            print(f"Wrapper : EN COURS (PID {pid})")
        except (ValueError, OSError, ProcessLookupError):
            print("Wrapper : PID file présent mais processus mort")
    else:
        print("Wrapper : ARRÊTÉ")
    
    # Transmetteur
    if transmetteur_est_vivant():
        pid = int(TRANSMISEUR_PID_FILE.read_text().strip())
        print(f"Transmetteur : EN COURS (PID {pid})")
    else:
        print("Transmetteur : ARRÊTÉ")
    
    # État transmetteur (depuis son state file)
    state_file = CABLE / "transmetteur_p086_state.json"
    if state_file.exists():
        try:
            etat = json.loads(state_file.read_text(encoding="utf-8"))
            print(f"Total transmissions : {etat.get('total_transmissions', 0)}")
            print(f"Total succès : {etat.get('total_succes', 0)}")
            print(f"Total échecs : {etat.get('total_echecs', 0)}")
            print(f"Dernier cycle : {etat.get('dernier_cycle', 0)}")
            print(f"Dernier horodatage : {etat.get('dernier_horodatage', 'jamais')}")
        except (json.JSONDecodeError, OSError):
            print("État transmetteur : illisible")
    
    # Tick counter base
    tick_counter = CABLE / "tick_counter.json"
    if tick_counter.exists():
        try:
            tick = json.loads(tick_counter.read_text(encoding="utf-8"))
            print(f"Tick counter (base) : {tick.get('total_cycles', 0)} cycles")
        except (json.JSONDecodeError, OSError):
            pass

def mode_stop() -> None:
    if not WRAPPER_PID_FILE.exists():
        print("Wrapper non trouvé.")
        return
    try:
        pid = int(WRAPPER_PID_FILE.read_text().strip())
        os.kill(pid, signal.SIGTERM)
        print(f"SIGTERM envoyé au wrapper (PID {pid}).")
        for _ in range(10):
            if not WRAPPER_PID_FILE.exists():
                print("Wrapper arrêté.")
                return
            time.sleep(0.5)
        print("Wrapper peut encore tourner.")
    except (ValueError, OSError, ProcessLookupError) as e:
        print(f"Erreur : {e}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "--daemon":
            if os.fork() > 0:
                sys.exit(0)
            os.setsid()
            if os.fork() > 0:
                sys.exit(0)
            sys.stdout = open(WRAPPER_LOG_FILE, "a", encoding="utf-8")
            sys.stderr = sys.stdout
            boucle_wrapper()
        elif cmd == "--status":
            mode_status()
        elif cmd == "--stop":
            mode_stop()
        else:
            print("Usage: python3 transmetteur_wrapper.py [--daemon|--status|--stop]")
            sys.exit(1)
    else:
        print("Usage: python3 transmetteur_wrapper.py [--daemon|--status|--stop]")
        sys.exit(1)