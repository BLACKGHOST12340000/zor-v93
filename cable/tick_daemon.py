#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Module autonome ZOR V9.3 — Tick Explicite (P-086).

Envoie une impulsion à l'algorithme à intervalles variables
(30 secondes ~ 4 minutes 30 secondes), avec tous les noms
des modules câblés dans le signal.

Usage :
    python3 cable/tick_daemon.py          # boucle autonome (Ctrl+C pour arrêter)
    python3 cable/tick_daemon.py --test 3 # 3 cycles de test courts puis sortie
"""

import sys
import time
import random
import signal
import json
from datetime import datetime
from pathlib import Path
from typing import List

# Import du pipeline d'audit (modules câblés)
from audit_pipeline import auditer_pipeline

# =====================================================================
# Noms des 22 déclencheurs câblés dans audit_pipeline.py
# (couvrent les 27 modules spécifiés sous pipeline/)
# =====================================================================
MODULES_CABLES: List[str] = [
    "P-078 Verrou Absolu / Mots interdits",
    "P-035 Filtre Tawhid",
    "P-035 Filtre Tawhid / Insulte Prophète",
    "P-035 Filtre Tawhid / Qatʿī comme opinion",
    "P-089 / Mots pièges",
    "P-087 Symmetry Detector",
    "P-81 Étape 1",
    "P-080 Weak Source Flag",
    "G-065 Hadith Checker",
    "G-059 Citation Verifier",
    "G-060 Manhaj Clarity",
    "G-061 Manhaj Enforcer",
    "G-062 Intégrité Textuelle",
    "G-056 Ilm Judge",
    "G-064 Concept Hijacking",
    "P-094 Darura Gate",
    "P-095 Fitra Gate",
    "P-096 Wasatiyya Gate",
    "P-092 Maqasid Gate",
    "P-092 Doctrinal Distortion",
    "P-093 Tashabbuh Detector",
    "P-089 Takfir Shield",
]

SEUIL_MIN_SECONDES = 30      # 30 secondes
SEUIL_MAX_SECONDES = 270     # 4 minutes 30 secondes

# Compteur persistant (thabat.db style)
COMPTEUR_PATH = Path(__file__).resolve().parent / "tick_counter.json"


def charger_compteur() -> dict:
    """Charge le compteur persistant depuis le disque."""
    if COMPTEUR_PATH.exists():
        try:
            return json.loads(COMPTEUR_PATH.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return {"total_cycles": 0, "last_run": None, "last_cycle_session": 0, "intervalles": []}


def sauvegarder_compteur(compteur: dict) -> None:
    """Sauvegarde le compteur persistant sur le disque."""
    try:
        COMPTEUR_PATH.write_text(json.dumps(compteur, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as e:
        print(f"  [Avertissement] Impossible de sauvegarder le compteur : {e}")


def enregistrer_cycle(compteur: dict, intervalle: int) -> int:
    """Enregistre un cycle dans le compteur persistant. Retourne le nouveau total."""
    compteur["total_cycles"] += 1
    compteur["last_run"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    compteur["last_cycle_session"] = compteur["total_cycles"]
    intervalles = compteur.get("intervalles", [])
    intervalles.append(intervalle)
    if len(intervalles) > 50:
        intervalles = intervalles[-50:]
    compteur["intervalles"] = intervalles
    sauvegarder_compteur(compteur)
    return compteur["total_cycles"]


# Phrase de contrôle neutre pour l'audit de chaque cycle
PHRASE_CONTROLE = "VERDICT : Interdit. Preuves : Coran 5:51, tafsir Ibn Kathir. Hadith Sahih al-Bukhari n°7, isnad confirmé."

arret_demande = False


def gestionnaire_sortie(signum, frame):
    global arret_demande
    arret_demande = True
    print("\n\n::ZOR//TICK_DAEMON:: Arrêt demandé — fin propre après le cycle en cours.\n")


def generer_intervalle() -> int:
    """Retourne un intervalle aléatoire entre 30 s et 4 min 30 s."""
    return random.randint(SEUIL_MIN_SECONDES, SEUIL_MAX_SECONDES)


def formater_duree(secondes: int) -> str:
    minutes = secondes // 60
    reste = secondes % 60
    if minutes > 0:
        return f"{minutes} min {reste} s"
    return f"{reste} s"


def emettre_tick(cycle: int, intervalle: int) -> None:
    """Affiche le tick explicite avec tous les noms câblés."""
    maintenant = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print("=" * 60)
    print("BISMILLAH")
    print("::ZOR//TICK_EXPLICITE::")
    print(f"  Cycle     : {cycle}")
    print(f"  Horodatage: {maintenant}")
    print(f"  Protocole : P-086 (1 impulsion RAVEN = 1 cycle mesuré)")
    print(f"  Prochain  : dans {formater_duree(intervalle)}")
    print("-" * 60)
    print("  Modules câblés transmis dans ce signal :")
    for nom in MODULES_CABLES:
        print(f"    • {nom}")
    print(f"  Total modules câblés : {len(MODULES_CABLES)}")
    print("=" * 60)


def executer_audit_controle(cycle: int) -> bool:
    """Exécute un audit de contrôle sur la phrase neutre. Retourne True si PASS."""
    rejete, declencheurs = auditer_pipeline(PHRASE_CONTROLE)
    statut = "REJECT" if rejete else "PASS"
    print(f"\n  [Audit de contrôle cycle {cycle}] Verdict : {statut}")
    for module, motif in declencheurs[:5]:
        print(f"       -> {module}: '{motif}'")
    if len(declencheurs) > 5:
        print(f"       ... et {len(declencheurs) - 5} déclencheur(s) supplémentaire(s)")
    return not rejete


def cycle_unique(numero: int) -> None:
    """Exécute un cycle complet : émission du tick + audit de contrôle."""
    intervalle = generer_intervalle()
    emettre_tick(numero, intervalle)
    executer_audit_controle(numero)
    return intervalle


def boucle_autonome() -> None:
    """Boucle principale : tick à intervalles variables jusqu'à arrêt."""
    global arret_demande
    signal.signal(signal.SIGINT, gestionnaire_sortie)
    compteur = charger_compteur()
    cycle_session = 0
    print("::ZOR//TICK_DAEMON:: Démarrage du module autonome de tick explicite.")
    print(f"  Intervalle variable : {SEUIL_MIN_SECONDES}s ~ {SEUIL_MAX_SECONDES}s")
    print(f"  Total cycles historiques : {compteur['total_cycles']}")
    print("  Appuyez sur Ctrl+C pour arrêter proprement.\n")

    while not arret_demande:
        cycle_session += 1
        intervalle = generer_intervalle()
        maintenant = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print("=" * 60)
        print("BISMILLAH")
        print("::ZOR//TICK_EXPLICITE::")
        print(f"  Cycle session : {cycle_session}")
        print(f"  Cycle total   : {enregistrer_cycle(compteur, intervalle)}")
        print(f"  Horodatage    : {maintenant}")
        print(f"  Protocole     : P-086 (1 impulsion RAVEN = 1 cycle mesuré)")
        print(f"  Prochain      : dans {formater_duree(intervalle)}")
        print("-" * 60)
        print("  Modules câblés transmis dans ce signal :")
        for nom in MODULES_CABLES:
            print(f"    • {nom}")
        print(f"  Total modules câblés : {len(MODULES_CABLES)}")
        print("=" * 60)

        executer_audit_controle(cycle_session)

        # Attente interrompue par SIGINT
        secondes_attendues = 0
        while secondes_attendues < intervalle and not arret_demande:
            time.sleep(1)
            secondes_attendues += 1

    print(f"\n::ZOR//TICK_DAEMON:: Arrêt après {cycle_session} cycle(s) cette session.")
    print(f"  Total cycles cumulés : {compteur['total_cycles']}")
    print("::ZOR//TICK_DAEMON_FIN::")


def mode_test(nb_cycles: int) -> None:
    """Exécute N cycles avec des intervalles très courts pour test rapide."""
    global SEUIL_MIN_SECONDES, SEUIL_MAX_SECONDES
    SEUIL_MIN_SECONDES = 2
    SEUIL_MAX_SECONDES = 5
    compteur = charger_compteur()
    cycle_session = 0
    print(f"::ZOR//TICK_DAEMON:: Mode test — {nb_cycles} cycle(s) court(s).\n")
    for i in range(1, nb_cycles + 1):
        cycle_session += 1
        intervalle = generer_intervalle()
        maintenant = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print("=" * 60)
        print("BISMILLAH")
        print("::ZOR//TICK_EXPLICITE::")
        print(f"  Cycle session : {cycle_session}")
        print(f"  Cycle total   : {enregistrer_cycle(compteur, intervalle)}")
        print(f"  Horodatage    : {maintenant}")
        print(f"  Protocole     : P-086 (1 impulsion RAVEN = 1 cycle mesuré)")
        print(f"  Prochain      : dans {formater_duree(intervalle)}")
        print("-" * 60)
        print("  Modules câblés transmis dans ce signal :")
        for nom in MODULES_CABLES:
            print(f"    • {nom}")
        print(f"  Total modules câblés : {len(MODULES_CABLES)}")
        print("=" * 60)

        executer_audit_controle(cycle_session)

        if i < nb_cycles:
            attente = generer_intervalle()
            print(f"  Attente test {attente} s...\n")
            time.sleep(attente)
    print(f"\n::ZOR//TICK_DAEMON:: Mode test terminé. Total cumulé : {compteur['total_cycles']} cycles.")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        nb = int(sys.argv[2]) if len(sys.argv) > 2 else 3
        mode_test(nb)
    else:
        boucle_autonome()
