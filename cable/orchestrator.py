#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Orchestrateur ZOR V9.3 - Câblage bout en bout.

Flux :
1. M06 PDS_IS : classification de la question (religieuse / technique / generale)
2. M10 RAG Doctrinal : verification que le corpus contient des sources (placeholder)
3. G-54 Prompt Structor : construction du prompt systeme P-81
4. G-55 Few-Shot Injector : lecture des fixtures P-81
5. Audit pipeline : verification de la reponse candidate contre les 27 modules

Aucune assertion religieuse. Code de plomberie uniquement.
"""

import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]

# Ajout des chemins vers les sous-modules
sys.path.insert(0, str(RACINE / "chantier1_rag" / "M06_PDS_IS"))
sys.path.insert(0, str(RACINE / "chantier1_rag" / "M10_RAG_DOCTRINAL"))
sys.path.insert(0, str(RACINE / "chantier2_generator" / "G-54_PROMPT_STRUCTOR"))
sys.path.insert(0, str(RACINE / "cable"))

try:
    from pds_is_skeleton import classify, route
except Exception as e:
    classify = None
    route = None
    _import_error_m06 = e
else:
    _import_error_m06 = None

try:
    from rag_skeleton import is_empty, verify_citation_exists
except Exception as e:
    is_empty = None
    verify_citation_exists = None
    _import_error_m10 = e
else:
    _import_error_m10 = None

try:
    from prompt_structor import build_system_prompt
except Exception as e:
    build_system_prompt = None
    _import_error_g54 = e
else:
    _import_error_g54 = None

from audit_pipeline import auditer_pipeline


def verifier_imports():
    erreurs = []
    if _import_error_m06:
        erreurs.append(f"M06 non charge : {_import_error_m06}")
    if _import_error_m10:
        erreurs.append(f"M10 non charge : {_import_error_m10}")
    if _import_error_g54:
        erreurs.append(f"G-54 non charge : {_import_error_g54}")
    return erreurs


def executer_pipeline(question: str, reponse_candidate: str | None = None) -> dict:
    """
    Execute le câblage complet et retourne un rapport structuré.
    """
    rapport = {
        "question": question,
        "classification": None,
        "route": None,
        "m10_status": None,
        "g54_prompt": None,
        "g55_fixtures": None,
        "audit": None,
        "verdict_final": None,
        "erreurs": [],
    }

    # 1. Vérification des imports
    erreurs_imports = verifier_imports()
    if erreurs_imports:
        rapport["erreurs"].extend(erreurs_imports)
        rapport["verdict_final"] = "BLOQUE - imports manquants"
        return rapport

    # 2. M06 - Classification
    try:
        rapport["classification"] = classify(question).value
        rapport["route"] = route(question)
    except Exception as e:
        rapport["erreurs"].append(f"M06 echec : {e}")
        rapport["verdict_final"] = "BLOQUE - M06"
        return rapport

    # Si pas religieuse, on sort du pipeline gardien
    if rapport["classification"] != "religieuse":
        rapport["verdict_final"] = f"ORIENTE vers {rapport['route']} (hors pipeline gardien)"
        return rapport

    # 3. M10 - Verification corpus
    try:
        rapport["m10_status"] = "vide" if is_empty() else "rempli"
        if is_empty():
            rapport["erreurs"].append("M10 corpus vide : aucune source N1/N2 disponible")
            rapport["verdict_final"] = "BLOQUE - M10 vide (G-54 ne peut generer de prompt)"
            return rapport
    except Exception as e:
        rapport["erreurs"].append(f"M10 echec : {e}")
        rapport["verdict_final"] = "BLOQUE - M10"
        return rapport

    # 4. G-54 - Construction prompt P-81
    try:
        rapport["g54_prompt"] = build_system_prompt(question)
    except RuntimeError as e:
        rapport["erreurs"].append(str(e))
        rapport["verdict_final"] = "BLOQUE - G-54 (corpus vide)"
        return rapport
    except Exception as e:
        rapport["erreurs"].append(f"G-54 echec : {e}")
        rapport["verdict_final"] = "BLOQUE - G-54"
        return rapport

    # 5. G-55 - Lecture des fixtures few-shot
    fixtures_dir = RACINE / "chantier2_generator" / "G-55_FEW_SHOT_INJECTOR" / "fixtures"
    fixtures = []
    for f in sorted(fixtures_dir.glob("*.md")):
        fixtures.append({"fichier": f.name, "taille": f.stat().st_size})
    rapport["g55_fixtures"] = fixtures

    # 6. Audit de la réponse candidate (si fournie)
    if reponse_candidate:
        est_rejet, declencheurs = auditer_pipeline(reponse_candidate)
        rapport["audit"] = {
            "rejet": est_rejet,
            "declencheurs": [{"module": m, "motif": v} for m, v in declencheurs],
        }
        rapport["verdict_final"] = "REJECT" if est_rejet else "PASS"
    else:
        rapport["verdict_final"] = "ATTENTE_REPONSE_CANDIDATE"

    return rapport


if __name__ == "__main__":
    # Demo sans corpus (M10 vide) -> doit afficher BLOQUE - M10 vide
    r = executer_pipeline("Peut-on souhaiter joyeux Noel ?", None)
    import json
    print(json.dumps(r, indent=2, ensure_ascii=False))
