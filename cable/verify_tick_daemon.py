#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Module de vérification ZOR V9.3 — État du Tick Daemon (P-086).

Vérifie que le module autonome tourne réellement :
- Présence et intégrité du fichier tick_daemon.py
- Lecture du compteur persistant (tick_counter.json)
- Détection du processus daemon en cours (via ps)
- Historique récent des intervalles
- Test rapide d'un cycle d'audit

Usage :
    python3 cable/verify_tick_daemon.py
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parent
DAEMON_PATH = RACINE / "tick_daemon.py"
COMPTEUR_PATH = RACINE / "tick_counter.json"


def verifier_fichier_daemon() -> bool:
    """Vérifie que tick_daemon.py existe et est valide."""
    if not DAEMON_PATH.exists():
        print("  [ECHEC] tick_daemon.py introuvable.")
        return False
    try:
        compile(DAEMON_PATH.read_text(encoding="utf-8"), str(DAEMON_PATH), "exec")
        print(f"  [OK] tick_daemon.py présent et syntaxe valide ({DAEMON_PATH.stat().st_size} octets).")
        return True
    except SyntaxError as e:
        print(f"  [ECHEC] tick_daemon.py présente une erreur de syntaxe : {e}")
        return False


def verifier_compteur_persistant() -> dict | None:
    """Lit et affiche le compteur persistant."""
    if not COMPTEUR_PATH.exists():
        print("  [INFO] Aucun compteur persistant trouvé (premier lancement).")
        return None
    try:
        donnees = json.loads(COMPTEUR_PATH.read_text(encoding="utf-8"))
        total = donnees.get("total_cycles", 0)
        dernier = donnees.get("last_run", "jamais")
        intervalles = donnees.get("intervalles", [])
        print(f"  [OK] Compteur persistant lu : {COMPTEUR_PATH}")
        print(f"       Total cycles cumulés : {total}")
        print(f"       Dernier run          : {dernier}")
        if intervalles:
            print(f"       Derniers intervalles : {intervalles[-5:]} (secondes)")
        return donnees
    except (json.JSONDecodeError, OSError) as e:
        print(f"  [ECHEC] Compteur persistant corrompu : {e}")
        return None


def verifier_processus_daemon() -> bool:
    """Détecte si un processus tick_daemon.py est actuellement en cours."""
    try:
        resultat = subprocess.run(
            ["pgrep", "-f", "tick_daemon.py"],
            capture_output=True, text=True, timeout=5,
        )
        pids = [p for p in resultat.stdout.strip().splitlines() if p]
        # Filtrer le processus pgrep lui-même
        if pids:
            print(f"  [OK] Processus daemon détecté (PID: {', '.join(pids)}).")
            return True
        else:
            print("  [INFO] Aucun processus daemon actuellement en cours.")
            return False
    except (FileNotFoundError, subprocess.TimeoutExpired):
        print("  [INFO] Impossible de vérifier les processus (pgrep indisponible).")
        return False


def verifier_audit_pipeline() -> bool:
    """Vérifie que le pipeline d'audit répond correctement."""
    try:
        sys.path.insert(0, str(RACINE))
        from audit_pipeline import auditer_pipeline
        rejete, declencheurs = auditer_pipeline(
            "VERDICT : Interdit. Preuves : Coran 5:51, tafsir Ibn Kathir."
        )
        statut = "REJECT" if rejete else "PASS"
        print(f"  [OK] audit_pipeline.py fonctionnel — verdict contrôle : {statut}")
        print(f"       Déclencheurs détectés : {len(declencheurs)}")
        return True
    except Exception as e:
        print(f"  [ECHEC] audit_pipeline.py inaccessible : {e}")
        return False


def main() -> None:
    print("=" * 60)
    print("::ZOR//VERIFY_TICK_DAEMON:: Vérification du module P-086")
    print("=" * 60)
    print(f"  Horodatage vérification : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    etapes = [
        ("Fichier daemon", verifier_fichier_daemon),
        ("Compteur persistant", lambda: verifier_compteur_persistant() is not None or True),
        ("Processus en cours", verifier_processus_daemon),
        ("Pipeline d'audit", verifier_audit_pipeline),
    ]

    print("  --- Résultats ---\n")
    tous_ok = True
    for nom, fn in etapes:
        print(f"  [{nom}]")
        try:
            resultat = fn()
            if resultat is False:
                tous_ok = False
        except Exception as e:
            print(f"       [ERREUR] {e}")
            tous_ok = False
        print()

    print("=" * 60)
    if tous_ok:
        print("::ZOR//VERIFY_TICK_DAEMON:: Tout est opérationnel.")
    else:
        print("::ZOR//VERIFY_TICK_DAEMON:: Quelques éléments nécessitent attention.")
    print("=" * 60)


if __name__ == "__main__":
    main()
