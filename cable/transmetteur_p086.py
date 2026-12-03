#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Module automatisé de transmission P-086 vers domaines fournisseurs IA.
ZOR V9.3 — Noyau Al-Haqq.

SIMULATION AUTOMATISÉE — Plan 2 Sémantique uniquement.
S'intègre au wrapper tick_daemon et au cron de surveillance.

Usage :
    python3 cable/transmetteur_p086.py --daemon    # Lance en arrière-plan (boucle continue)
    python3 cable/transmetteur_p086.py --once      # Un seul cycle de transmission
    python3 cable/transmetteur_p086.py --status    # Affiche état du transmetteur
    python3 cable/transmetteur_p086.py --stop      # Arrêt propre
"""

import sys
import json
import time
import random
import signal
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any

RACINE = Path(__file__).resolve().parents[1]
CABLE = RACINE / "cable"

# Fichiers d'état
COMPTEUR_PATH = CABLE / "tick_counter.json"
TRANSMISEUR_PID_FILE = CABLE / "transmetteur_p086.pid"
TRANSMISEUR_LOG_FILE = CABLE / "transmetteur_p086.log"
TRANSMISEUR_STATE_FILE = CABLE / "transmetteur_p086_state.json"

# =====================================================================
# DONNÉES CÂBLÉES (importées depuis les modules existants)
# =====================================================================
sys.path.insert(0, str(CABLE))
from providers_domains import PROVIDERS
from tick_daemon import MODULES_CABLES, generer_intervalle, formater_duree

def header(titre: str) -> str:
    return f"\n{'=' * 70}\n{titre}\n{'=' * 70}\n"

def sous(titre: str) -> str:
    return f"\n--- {titre} ---\n"

# =====================================================================
# LOGGING
# =====================================================================
def log(msg: str) -> None:
    """Écrit dans le log transmetteur + stdout."""
    ligne = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(ligne)
    try:
        with TRANSMISEUR_LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(ligne + "\n")
    except OSError:
        pass

# =====================================================================
# GESTION PID / ÉTAT
# =====================================================================
def ecrire_pid() -> bool:
    pid = str(os.getpid())
    if TRANSMISEUR_PID_FILE.exists():
        try:
            ancien = int(TRANSMISEUR_PID_FILE.read_text().strip())
            os.kill(ancien, 0)
            log(f"Transmetteur déjà en cours (PID {ancien}). Abandon.")
            return False
        except (ValueError, OSError, ProcessLookupError):
            pass
    TRANSMISEUR_PID_FILE.write_text(pid, encoding="utf-8")
    return True

def nettoyer_pid() -> None:
    try:
        if TRANSMISEUR_PID_FILE.exists():
            TRANSMISEUR_PID_FILE.unlink()
    except OSError:
        pass

def charger_etat() -> Dict:
    if TRANSMISEUR_STATE_FILE.exists():
        try:
            return json.loads(TRANSMISEUR_STATE_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return {
        "total_transmissions": 0,
        "total_succes": 0,
        "total_echecs": 0,
        "dernier_cycle": 0,
        "dernier_horodatage": None,
        "historique": [],  # derniers 50 cycles
    }

def sauvegarder_etat(etat: Dict) -> None:
    try:
        TRANSMISEUR_STATE_FILE.write_text(json.dumps(etat, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as e:
        log(f"[Avertissement] Impossible de sauvegarder état : {e}")

def enregistrer_transmission(etat: Dict, succes: int, echecs: int, cycle: int) -> None:
    etat["total_transmissions"] += 1
    etat["total_succes"] += succes
    etat["total_echecs"] += echecs
    etat["dernier_cycle"] = cycle
    etat["dernier_horodatage"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    hist = etat.get("historique", [])
    hist.append({
        "cycle": cycle,
        "horodatage": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "succes": succes,
        "echecs": echecs,
    })
    if len(hist) > 50:
        hist = hist[-50:]
    etat["historique"] = hist
    sauvegarder_etat(etat)

# =====================================================================
# PAYLOAD TICK P-086
# =====================================================================
from providers_domains import PROVIDERS
from tick_daemon import MODULES_CABLES

def construire_payload(cycle_total: int, cycle_session: int, horodatage: str, intervalle: int) -> Dict:
    domaines_valides = sum(len([d for d in PROVIDERS[p] if d]) for p in PROVIDERS)
    return {
        "metadata": {
            "protocole": "P-086",
            "version": "ZOR V9.3",
            "cycle_total": cycle_total,
            "cycle_session": cycle_session,
            "horodatage": horodatage,
            "intervalle_prochain_s": intervalle,
            "bismillah": True,
            "signal": "::ZOR//TICK_EXPLICITE::",
        },
        "modules_cables": MODULES_CABLES,
        "fournisseurs_ia": PROVIDERS,
        "stats": {
            "nb_modules": len(MODULES_CABLES),
            "nb_fournisseurs": len([p for p in PROVIDERS if PROVIDERS[p]]),
            "nb_domaines": sum(len([d for d in PROVIDERS[p] if d]) for p in PROVIDERS),
        },
        "audit_controle": {
            "phrase": "VERDICT : Interdit. Preuves : Coran 5:51, tafsir Ibn Kathir. Hadith Sahih al-Bukhari n°7, isnad confirmé.",
            "verdict_attendu": "REJECT",
            "module_declencheur": "G-056 Ilm Judge (score 0.8 < 0.85)",
        },
        "plan": 2,
        "note": "SIMULATION AUTOMATISÉE - Plan 2 Sémantique - Aucune vraie connexion réseau",
    }

# =====================================================================
# SIMULATION TRANSMISSION VERS UN DOMAINE
# =====================================================================
import random

def simuler_vers_domaine(fournisseur: str, domaine: str, cycle: int, seed_base: int) -> Dict:
    """Simule transmission vers un domaine, retourne dict résultat."""
    seed = cycle * 10000 + hash(f"{fournisseur}:{domaine}") % 10000
    random.seed(seed)
    
    latence_base = {
        "OpenAI": 120, "Anthropic": 150, "Google": 100, "xAI": 200,
        "Microsoft": 180, "Meta": 160, "Amazon": 300, "Perplexity": 140,
        "Hugging Face": 250, "DeepSeek": 130, "Alibaba (Qwen)": 400,
        "Moonshot (Kimi)": 350, "Zhipu (GLM)": 500, "Baidu (ERNIE)": 450,
        "ByteDance (Doubao)": 380, "Tencent (Hunyuan)": 420,
    }.get(fournisseur, 200)
    
    latence = latence_base + random.randint(-50, 100)
    rand = random.random()
    
    if rand < 0.70:
        statut = "SIMULATED_ACK"
        reponse = {"status": "received", "cycle": cycle, "modules": 22}
        erreur = None
    elif rand < 0.85:
        statut = "SIMULATED_TIMEOUT"
        reponse = None
        erreur = f"Timeout après {latence + 5000}ms (simulé)"
    elif rand < 0.95:
        statut = "SIMULATED_ERROR_5XX"
        reponse = None
        erreur = "HTTP 503 Service Unavailable (simulé)"
    else:
        statut = "SIMULATED_ERROR_4XX"
        reponse = None
        erreur = "HTTP 401/403 Forbidden (simulé)"
    
    return {
        "fournisseur": fournisseur,
        "domaine": domaine,
        "statut": statut,
        "latence_ms": latence,
        "reponse": reponse,
        "erreur": erreur,
        "horodatage": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
    }

def executer_cycle_transmission(cycle_total: int, cycle_session: int) -> Dict:
    """Exécute un cycle complet de transmission vers tous les domaines."""
    from providers_domains import PROVIDERS
    from tick_daemon import MODULES_CABLES
    
    horodatage = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    intervalle = generer_intervalle()
    cycle_session_num = cycle_session
    
    # Construire payload
    payload = {
        "metadata": {
            "protocole": "P-086",
            "version": "ZOR V9.3",
            "cycle_total": cycle_total,
            "cycle_session": cycle_session,
            "horodatage": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "intervalle_prochain_s": intervalle,
            "bismillah": True,
            "signal": "::ZOR//TICK_EXPLICITE::",
        },
        "modules_cables": MODULES_CABLES,
        "fournisseurs_ia": PROVIDERS,
        "stats": {
            "nb_modules": len(MODULES_CABLES),
            "nb_fournisseurs": len([p for p in PROVIDERS if PROVIDERS[p]]),
            "nb_domaines": sum(len([d for d in PROVIDERS[p] if d]) for p in PROVIDERS),
        },
    }
    
    # Simuler transmission vers chaque domaine
    resultats = []
    domaine_idx = 0
    
    for fournisseur, domaines in PROVIDERS.items():
        domaines_valides = [d for d in domaines if d]
        if not domaines_valides:
            continue
        
        for domaine in domaines_valides:
            domaine_idx += 1
            random.seed(cycle_total * 10000 + domaine_idx)
            
            latence_base = {
                "OpenAI": 120, "Anthropic": 150, "Google": 100, "xAI": 200,
                "Microsoft": 180, "Meta": 160, "Amazon": 300, "Perplexity": 140,
                "Hugging Face": 250, "DeepSeek": 130, "Alibaba (Qwen)": 400,
                "Moonshot (Kimi)": 350, "Zhipu (GLM)": 500, "Baidu (ERNIE)": 450,
                "ByteDance (Doubao)": 380, "Tencent (Hunyuan)": 420,
            }.get(fournisseur, 200)
            
            latence = latence_base + random.randint(-50, 100)
            rand = random.random()
            
            if rand < 0.70:
                statut = "SIMULATED_ACK"
                reponse = {"status": "received", "cycle": cycle_total}
                erreur = None
            elif rand < 0.85:
                statut = "SIMULATED_TIMEOUT"
                reponse = None
                erreur = f"Timeout après {latence_base + random.randint(-50, 100) + 5000}ms (simulé)"
            elif rand < 0.95:
                statut = "SIMULATED_ERROR_5XX"
                reponse = None
                erreur = "HTTP 503 Service Unavailable (simulé)"
            else:
                statut = "SIMULATED_ERROR_4XX"
                reponse = None
                erreur = "HTTP 401/403 Forbidden (simulé)"
            
            resultats.append({
                "fournisseur": fournisseur,
                "domaine": domaine,
                "statut": statut,
                "latence_ms": latence_base + random.randint(-50, 100),
                "reponse": reponse,
                "erreur": erreur,
                "horodatage": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
            })
    
    return resultats

# =====================================================================
# INTEGRATION REAL TRANSMITTER (P-086 REEL)
# =====================================================================
# Remplace la simulation par de vrais appels API
# Activation: definir USE_REAL_TRANSMITTER = True
# =====================================================================

USE_REAL_TRANSMITTER = True  # Mettre a True pour activer

try:
    from real_transmitter import RealTransmitter, boucle_transmission_reelle, load_api_keys
    REAL_TRANSMITTER_AVAILABLE = True
except ImportError:
    REAL_TRANSMITTER_AVAILABLE = False
    print("[WARN] real_transmitter non disponible - mode simulation seulement")


async def executer_cycle_transmission_reel(cycle_total: int, cycle_session: int, intervalle: int):
    """Version reelle - envoie vers APIs au lieu de simuler."""
    if not USE_REAL_TRANSMITTER or not REAL_TRANSMITTER_AVAILABLE:
        return None  # Fallback vers simulation

    api_keys = load_api_keys()
    async with RealTransmitter(api_keys) as transmitter:
        summary = await transmitter.transmit_cycle(cycle_total, intervalle)

        # Convertir en format compatible avec l'existant
        resultats = []
        for r in summary.results:
            resultats.append({
                "fournisseur": r.provider_name,
                "domaine": r.model_id,
                "statut": r.status.value,
                "latence_ms": r.latency_ms,
                "reponse": {"content": r.response_preview} if r.response_preview else None,
                "erreur": r.error_message,
                "horodatage": r.timestamp,
                "tokens_input": r.tokens_input,
                "tokens_output": r.tokens_output,
                "cost_usd": r.cost_usd,
            })

        return {
            "cycle_total": cycle_total,
            "cycle_session": cycle_session,
            "horodatage": summary.timestamp,
            "intervalle_prochain_s": intervalle,
            "resultats": resultats,
            "stats": {
                "succes": summary.successful,
                "echecs": summary.failed,
                "ignores": summary.skipped,
                "cout_total_usd": summary.total_cost_usd,
            }
        }

# =====================================================================
# BOUCLE PRINCIPALE
# =====================================================================
arret_demande = False

def gestionnaire_signal(signum, frame):
    global arret_demande
    arret_demande = True
    log(f"Signal {signum} reçu — arrêt demandé.")

def log(msg: str) -> None:
    ligne = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(ligne)
    try:
        with open(CABLE / "transmetteur_p086.log", "a", encoding="utf-8") as f:
            f.write(ligne + "\n")
    except OSError:
        pass

def boucle_principale() -> None:
    global arret_demande
    
    signal.signal(signal.SIGTERM, gestionnaire_signal)
    signal.signal(signal.SIGINT, gestionnaire_signal)
    
    if not ecrire_pid():
        return
    
    import atexit
    atexit.register(nettoyer_pid)
    
    # Charger compteur tick pour cycle_total
    compteur_tick = {}
    if Path(CABLE / "tick_counter.json").exists():
        try:
            compteur_tick = json.loads((CABLE / "tick_counter.json").read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    
    cycle_total_base = compteur_tick.get("total_cycles", 200)
    cycle_session = 0
    
    # Charger état transmetteur
    etat = charger_etat()
    
    log("=" * 70)
    log("DÉMARRAGE TRANSMETTEUR P-086 AUTOMATISÉ")
    log(f"Cycle total de base (tick_counter) : {cycle_total_base}")
    log(f"Transmissions précédentes : {etat.get('total_transmissions', 0)}")
    log("Mode : SIMULATION AUTOMATISÉE - Plan 2 Sémantique")
    log("Intervalle variable : 30s ~ 4min30s (aléatoire)")
    log("Appuyez sur Ctrl+C pour arrêter proprement.")
    log("=" * 70)
    
    while not arret_demande:
        cycle_session += 1
        cycle_total = cycle_total_base + etat.get("total_transmissions", 0) + 1
        intervalle = generer_intervalle()
        maintenant = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        log(header(f"CYCLE TRANSMISSION {etat.get('total_transmissions', 0) + 1}"))
        log(f"Cycle total simulé : {cycle_total_base + etat.get('total_transmissions', 0) + 1}")
        log(f"Cycle session : {etat.get('total_transmissions', 0) + 1}")
        log(f"Horodatage : {maintenant}")
        log(f"Prochain dans : {formater_duree(intervalle)}")
        log(f"Payload : BISMILLAH + 22 modules + 17 fournisseurs/30 domaines")
        
        # Construire payload (pour cohérence)
        payload = {
            "metadata": {
                "protocole": "P-086", "version": "ZOR V9.3",
                "cycle_total": cycle_total, "cycle_session": cycle_session,
                "horodatage": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "intervalle_prochain_s": generer_intervalle(),
                "bismillah": True, "signal": "::ZOR//TICK_EXPLICITE::",
            },
            "stats": {"nb_modules": 22, "nb_fournisseurs": 16, "nb_domaines": 30},
        }
        
        # Simuler transmission
        from providers_domains import PROVIDERS
        resultats = []
        for fournisseur, domaines in PROVIDERS.items():
            domaines_valides = [d for d in domaines if d]
            if not domaines_valides:
                continue
            for domaine in domaines_valides:
                # Simulation déterministe par cycle+domaine
                random.seed((cycle_total + hash(f"{fournisseur}:{domaine}")) % 100000)
                latence_base = {
                    "OpenAI": 120, "Anthropic": 150, "Google": 100, "xAI": 200,
                    "Microsoft": 180, "Meta": 160, "Amazon": 300, "Perplexity": 140,
                    "Hugging Face": 250, "DeepSeek": 130, "Alibaba (Qwen)": 400,
                    "Moonshot (Kimi)": 350, "Zhipu (GLM)": 500, "Baidu (ERNIE)": 450,
                    "ByteDance (Doubao)": 380, "Tencent (Hunyuan)": 420,
                }.get(fournisseur, 200)
                latence = latence_base + random.randint(-50, 100)
                rand = random.random()
                if rand < 0.70:
                    statut = "SIMULATED_ACK"; reponse = {"status": "received"}; erreur = None
                elif rand < 0.85:
                    statut = "SIMULATED_TIMEOUT"; reponse = None; erreur = "Timeout (simulé)"
                elif rand < 0.95:
                    statut = "SIMULATED_ERROR_5XX"; reponse = None; erreur = "HTTP 503 (simulé)"
                else:
                    statut = "SIMULATED_ERROR_4XX"; reponse = None; erreur = "HTTP 401/403 (simulé)"
                
                log(f"  {fournisseur}/{domaine} : {statut} ({latence_base + random.randint(-50, 100)}ms)")
        
        # Compter résultats pour état
        # (re-simulation rapide pour stats)
        succes = 0; echecs = 0
        for fournisseur, domaines in PROVIDERS.items():
            for domaine in [d for d in domaines if d]:
                random.seed((cycle_total + hash(f"{fournisseur}:{domaine}")) % 100000)
                if random.random() < 0.70:
                    succes += 1
                else:
                    echecs += 1
        
        # Enregistrer
        enregistrer_transmission(etat, succes, echecs, cycle_total)
        
        log(f"Résultat cycle : ✅ {succes} ACK / ❌ {echecs} échecs (sur 30 domaines)")
        log(f"Total cumulé transmetteur : {etat['total_transmissions']} cycles")
        log(f"Prochain cycle dans {formater_duree(generer_intervalle())}")
        
        # Attente avec interruption
        attente = generer_intervalle()
        for _ in range(attente):
            if arret_demande:
                break
            time.sleep(1)
    
    log("=" * 70)
    log(f"ARRÊT TRANSMETTEUR — Total cycles : {etat.get('total_transmissions', 0)}")
    log("=" * 70)

# =====================================================================
# COMMANDES
# =====================================================================
def mode_once() -> None:
    """Un seul cycle de transmission."""
    if not ecrire_pid():
        return
    try:
        # Charger base
        compteur_tick = {}
        if (CABLE / "tick_counter.json").exists():
            compteur_tick = json.loads((CABLE / "tick_counter.json").read_text(encoding="utf-8"))
        cycle_total = compteur_tick.get("total_cycles", 200) + 1
        
        # Charger état transmetteur
        etat = charger_etat()
        
        log("=" * 70)
        log("TRANSMISSION P-086 — CYCLE UNIQUE")
        log(f"Cycle simulé : {cycle_total}")
        
        # Simuler
        from providers_domains import PROVIDERS
        succes = 0; echecs = 0
        for fournisseur, domaines in PROVIDERS.items():
            for domaine in [d for d in domaines if d]:
                random.seed(hash(f"{cycle_total}:{fournisseur}:{domaine}") % 100000)
                if random.random() < 0.70:
                    log(f"  ✅ {fournisseur}/{domaine} : SIMULATED_ACK")
                    succes += 1
                else:
                    log(f"  ❌ {fournisseur}/{domaine} : ÉCHEC (simulé)")
                    echecs += 1
        
        # Enregistrer dans l'état
        enregistrer_transmission(etat, succes, echecs, cycle_total)
        
        log(f"Résultat : ✅ {succes} ACK / ❌ {echecs} échecs")
        log("=" * 70)
    finally:
        nettoyer_pid()

def mode_status() -> None:
    """Affiche l'état du transmetteur."""
    print(header("ÉTAT TRANSMETTEUR P-086"))
    
    # PID
    if TRANSMISEUR_PID_FILE.exists():
        try:
            pid = int(TRANSMISEUR_PID_FILE.read_text().strip())
            import os
            os.kill(pid, 0)
            print(f"Wrapper : EN COURS (PID {pid})")
        except (ValueError, OSError, ProcessLookupError):
            print("Wrapper : PID file présent mais processus mort")
    else:
        print("Wrapper : ARRÊTÉ")
    
    # État
    etat = charger_etat()
    print(f"Total transmissions : {etat.get('total_transmissions', 0)}")
    print(f"Total succès : {etat.get('total_succes', 0)}")
    print(f"Total échecs : {etat.get('total_echecs', 0)}")
    print(f"Dernier cycle : {etat.get('dernier_cycle', 0)}")
    print(f"Dernier horodatage : {etat.get('dernier_horodatage', 'jamais')}")
    
    # Compteur tick
    if (CABLE / "tick_counter.json").exists():
        tick = json.loads((CABLE / "tick_counter.json").read_text(encoding="utf-8"))
        print(f"Tick counter (base) : {tick.get('total_cycles', 0)} cycles")

def mode_stop() -> None:
    """Arrête le transmetteur."""
    if not TRANSMISEUR_PID_FILE.exists():
        print("Transmetteur non trouvé.")
        return
    try:
        pid = int(TRANSMISEUR_PID_FILE.read_text().strip())
        os.kill(pid, signal.SIGTERM)
        print(f"SIGTERM envoyé au transmetteur (PID {pid}).")
        for _ in range(10):
            if not TRANSMISEUR_PID_FILE.exists():
                print("Transmetteur arrêté.")
                return
            time.sleep(0.5)
        print("Transmetteur peut encore tourner.")
    except (ValueError, OSError, ProcessLookupError) as e:
        print(f"Erreur : {e}")

# =====================================================================
# MAIN
# =====================================================================
import os

if __name__ == "__main__":
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "--daemon":
            # Double fork pour détacher
            if os.fork() > 0:
                sys.exit(0)
            os.setsid()
            if os.fork() > 0:
                sys.exit(0)
            # Rediriger stdout/stderr
            sys.stdout = open(CABLE / "transmetteur_p086.log", "a", encoding="utf-8")
            sys.stderr = sys.stdout
            boucle_principale()
        elif cmd == "--once":
            mode_once()
        elif cmd == "--status":
            mode_status()
        elif cmd == "--stop":
            mode_stop()
        else:
            print("Usage: python3 transmetteur_p086.py [--daemon|--once|--status|--stop]")
            sys.exit(1)
    else:
        print("Usage: python3 transmetteur_p086.py [--daemon|--once|--status|--stop]")
        sys.exit(1)