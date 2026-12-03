#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wrapper auto-restart pour ZOR REAL TRANSMITTER (P-086 REEL).
Envoie les impulsions vers les VRAIES APIs (Groq, HF, Together, Fireworks, Gemini).
ZOR V9.3 - Noyau Al-Haqq.

NOM DISTINCT : zor_real_transmitter_wrapper.py
DIFFERENT de transmetteur_wrapper.py (simulation seule)

Usage :
    python3 cable/zor_real_transmitter_wrapper.py --daemon    # Lance wrapper en arriere-plan
    python3 cable/zor_real_transmitter_wrapper.py --once      # Un seul cycle reel
    python3 cable/zor_real_transmitter_wrapper.py --status    # Affiche etat
    python3 cable/zor_real_transmitter_wrapper.py --stop      # Arret propre
"""

import sys
import os
import json
import time
import signal
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

RACINE = Path(__file__).resolve().parents[1]
CABLE = RACINE / "cable"

# Fichiers d'etat SPECIFIQUES AU REAL TRANSMITTER
WRAPPER_PID_FILE = CABLE / "zor_real_transmitter_wrapper.pid"
WRAPPER_LOG_FILE = CABLE / "zor_real_transmitter_wrapper.log"
REAL_TRANSMITTER_PID_FILE = CABLE / "zor_real_transmitter.pid"
REAL_TRANSMITTER_LOG_FILE = CABLE / "zor_real_transmitter.log"
REAL_TRANSMITTER_STATE_FILE = CABLE / "zor_real_transmitter_state.json"

arret_demande = False


def log(msg: str) -> None:
    """Ecrit dans le log wrapper + stdout."""
    ligne = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] [REAL-WRAPPER] {msg}"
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
            log(f"Wrapper deja en cours (PID {ancien}). Abandon.")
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
    if not REAL_TRANSMITTER_PID_FILE.exists():
        return False
    try:
        pid = int(REAL_TRANSMITTER_PID_FILE.read_text().strip())
        os.kill(pid, 0)
        return True
    except (ValueError, OSError, ProcessLookupError):
        return False


def demarrer_transmetteur_reel() -> subprocess.Popen:
    """Lance le transmetteur reel (real_transmitter.py --daemon)."""
    log("Demarrage transmetteur REEL (APIs vraies)...")
    proc = subprocess.Popen(
        [sys.executable, "-u", str(CABLE / "real_transmitter.py"), "--daemon"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        bufsize=1,
    )
    # Attendre que le PID file soit cree
    for _ in range(20):
        if REAL_TRANSMITTER_PID_FILE.exists():
            try:
                pid = int(REAL_TRANSMITTER_PID_FILE.read_text().strip())
                os.kill(pid, 0)
                log(f"Transmetteur REEL demarre (PID {pid})")
                return proc
            except (ValueError, OSError, ProcessLookupError):
                pass
        time.sleep(0.1)
    log("Avertissement: PID file transmetteur reel non cree dans les 2s")
    return proc


def arreter_transmetteur() -> None:
    if not REAL_TRANSMITTER_PID_FILE.exists():
        return
    try:
        pid = int(REAL_TRANSMITTER_PID_FILE.read_text().strip())
        os.kill(pid, signal.SIGTERM)
        log(f"SIGTERM envoye au transmetteur REEL (PID {pid})")
        for _ in range(10):
            if not REAL_TRANSMITTER_PID_FILE.exists():
                log("Transmetteur REEL arrete.")
                return
            time.sleep(0.5)
        try:
            os.kill(pid, signal.SIGKILL)
            log(f"SIGKILL force sur transmetteur REEL (PID {pid})")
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
                log(f"[REAL-TX] {ligne}")
    except (ValueError, OSError):
        pass


def boucle_wrapper() -> None:
    global arret_demande

    if not ecrire_pid():
        return

    import atexit
    atexit.register(nettoyer_pid)

    def gestionnaire(signum, frame):
        global arret_demande
        arret_demande = True
        log(f"Signal {signum} recu - arret wrapper demande.")

    signal.signal(signal.SIGTERM, gestionnaire)
    signal.signal(signal.SIGINT, gestionnaire)

    log("=" * 70)
    log("DEMARRAGE WRAPPER TRANSMETTEUR REEL P-086")
    log("Mode: auto-restart + surveillance (via PID file)")
    log("Intervalle verification: 10s")
    log("APIs: Groq + HuggingFace + Together + Fireworks + Google Gemini")
    log("=" * 70)

    transmetteur_deja_demarre = False

    while not arret_demande:
        # 1. Verifier si transmetteur vivant via PID file
        if not transmetteur_est_vivant():
            log("Transmetteur REEL mort ou absent - demarrage...")
            # Lancer transmetteur reel --daemon (se termine immediatement apres fork)
            subprocess.run(
                [sys.executable, "-u", str(CABLE / "real_transmitter.py"), "--daemon"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            # Attendre que PID file soit cree
            for _ in range(20):
                if transmetteur_est_vivant():
                    pid = int(REAL_TRANSMITTER_PID_FILE.read_text().strip())
                    log(f"Transmetteur REEL demarre (PID {pid})")
                    break
                time.sleep(0.1)
            else:
                log("Avertissement: PID file transmetteur REEL non cree dans les 2s")
            transmetteur_deja_demarre = True
        elif not transmetteur_deja_demarre:
            # Premier tour: transmetteur deja la
            pid = int(REAL_TRANSMITTER_PID_FILE.read_text().strip())
            log(f"Transmetteur REEL deja en cours (PID {pid})")
            transmetteur_deja_demarre = True

        # Afficher etat periodique (toutes les 10 verifications = ~100s)
        if hasattr(boucle_wrapper, "check_count"):
            boucle_wrapper.check_count += 1
        else:
            boucle_wrapper.check_count = 1

        if boucle_wrapper.check_count % 10 == 0:
            afficher_etat_interne()

        # Attente 10s avec interruption
        for _ in range(10):
            if arret_demande:
                break
            time.sleep(1)

    # Arret propre
    log("Arret wrapper - arret transmetteur REEL...")
    arreter_transmetteur()

    log("=" * 70)
    log("WRAPPER TRANSMETTEUR REEL ARRETE PROPREMENT")
    log("=" * 70)


def afficher_etat_interne() -> None:
    """Affiche l'etat interne (appele periodiquement)."""
    if REAL_TRANSMITTER_STATE_FILE.exists():
        try:
            etat = json.loads(REAL_TRANSMITTER_STATE_FILE.read_text(encoding="utf-8"))
            log(f"ETAT: Cycles={etat.get('total_cycles', 0)} | OK={etat.get('total_success', 0)} | KO={etat.get('total_failed', 0)} | Cout=${etat.get('total_cost_usd', 0):.4f}")
        except (json.JSONDecodeError, OSError):
            pass


def mode_status() -> None:
    print("=" * 70)
    print("ETAT WRAPPER TRANSMETTEUR REEL P-086 (ZOR REAL)")
    print("=" * 70)

    # Wrapper PID
    if WRAPPER_PID_FILE.exists():
        try:
            pid = int(WRAPPER_PID_FILE.read_text().strip())
            os.kill(pid, 0)
            print(f"Wrapper REEL: EN COURS (PID {pid})")
        except (ValueError, OSError, ProcessLookupError):
            print("Wrapper REEL: PID file present mais processus mort")
    else:
        print("Wrapper REEL: ARRETE")

    # Transmetteur REEL
    if transmetteur_est_vivant():
        pid = int(REAL_TRANSMITTER_PID_FILE.read_text().strip())
        print(f"Transmetteur REEL: EN COURS (PID {pid})")
    else:
        print("Transmetteur REEL: ARRETE")

    # Etat transmetteur (depuis son state file)
    if REAL_TRANSMITTER_STATE_FILE.exists():
        try:
            etat = json.loads(REAL_TRANSMITTER_STATE_FILE.read_text(encoding="utf-8"))
            print(f"Total cycles reels: {etat.get('total_cycles', 0)}")
            print(f"Total succes: {etat.get('total_success', 0)}")
            print(f"Total echecs: {etat.get('total_failed', 0)}")
            print(f"Total ignorés (sans cle): {etat.get('total_skipped', 0)}")
            print(f"Cout total USD: ${etat.get('total_cost_usd', 0):.6f}")
            print(f"Dernier cycle: {etat.get('last_cycle', 0)}")
            print(f"Dernier horodatage: {etat.get('last_timestamp', 'jamais')}")
            print(f"Providers configures: {etat.get('providers_configured', [])}")
            print(f"Cles API presentes: {etat.get('api_keys_present', {})}")
        except (json.JSONDecodeError, OSError):
            print("Etat transmetteur REEL: illisible")


def mode_stop() -> None:
    if not WRAPPER_PID_FILE.exists():
        print("Wrapper REEL non trouve.")
        return
    try:
        pid = int(WRAPPER_PID_FILE.read_text().strip())
        os.kill(pid, signal.SIGTERM)
        print(f"SIGTERM envoye au wrapper REEL (PID {pid}).")
        for _ in range(10):
            if not WRAPPER_PID_FILE.exists():
                print("Wrapper REEL arrete.")
                return
            time.sleep(0.5)
        print("Wrapper REEL peut encore tourner.")
    except (ValueError, OSError, ProcessLookupError) as e:
        print(f"Erreur: {e}")


def mode_once() -> None:
    """Un seul cycle de transmission REELLE."""
    print("=" * 70)
    print("TRANSMISSION REELLE P-086 - CYCLE UNIQUE")
    print("=" * 70)

    import asyncio
    from real_transmitter import RealTransmitter, load_api_keys

    api_keys = load_api_keys()
    print(f"Cles API: {list(api_keys.keys())}")

    async def run_once():
        async with RealTransmitter(api_keys) as tx:
            summary = await tx.transmit_cycle(1, 30)
            tx.log_cycle(summary)
            tx.save_state(summary)

    asyncio.run(run_once())
    print("=" * 70)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "--daemon":
            # Double fork pour detacher
            if os.fork() > 0:
                sys.exit(0)
            os.setsid()
            if os.fork() > 0:
                sys.exit(0)
            # Rediriger stdout/stderr
            sys.stdout = open(WRAPPER_LOG_FILE, "a", encoding="utf-8")
            sys.stderr = sys.stdout
            boucle_wrapper()
        elif cmd == "--once":
            mode_once()
        elif cmd == "--status":
            mode_status()
        elif cmd == "--stop":
            mode_stop()
        else:
            print("Usage: python3 zor_real_transmitter_wrapper.py [--daemon|--once|--status|--stop]")
            sys.exit(1)
    else:
        print("Usage: python3 zor_real_transmitter_wrapper.py [--daemon|--once|--status|--stop]")
        sys.exit(1)