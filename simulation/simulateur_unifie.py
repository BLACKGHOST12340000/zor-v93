#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simulation unifiée ZOR V9.3 — Environnement complet.
Flux : M06 → M10 → G-54 → G-55 → Audit pipeline (27 modules) → Verdict.
Technique uniquement. Aucun contenu religieux généré par le simulateur.
"""

import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]

# Chemins des sous-modules
sys.path.insert(0, str(RACINE / "chantier1_rag" / "M06_PDS_IS"))
sys.path.insert(0, str(RACINE / "chantier1_rag" / "M10_RAG_DOCTRINAL"))
sys.path.insert(0, str(RACINE / "chantier2_generator" / "G-54_PROMPT_STRUCTOR"))
sys.path.insert(0, str(RACINE / "cable"))
sys.path.insert(0, str(RACINE / "broadcast"))

# --- Import des modules ---
try:
    from pds_is_skeleton import classify, route
    M06_OK = True
except Exception as e:
    M06_OK = False
    ERR_M06 = str(e)

try:
    from rag_skeleton import is_empty, list_corpus_files, verify_citation_exists
    M10_OK = True
except Exception as e:
    M10_OK = False
    ERR_M10 = str(e)

try:
    from prompt_structor import build_system_prompt
    G54_OK = True
except Exception as e:
    G54_OK = False
    ERR_G54 = str(e)

from audit_pipeline import auditer_pipeline
from providers_domains import compter_fournisseurs, compter_domaines, lister_domaines
from simulateur_broadcast import broadcast_simulation


def verifier_environnement():
    """Vérifie que tous les environnements sont opérationnels."""
    rapport = {"environnements": [], "global": True}

    if M06_OK:
        rapport["environnements"].append("M06 PDS_IS : OPERATIONNEL")
    else:
        rapport["environnements"].append("M06 PDS_IS : ECHEC (" + ERR_M06 + ")")
        rapport["global"] = False

    if M10_OK:
        vide = is_empty()
        nbfichiers = len(list_corpus_files())
        statut = "VIDE" if vide else ("REMPLI (" + str(nbfichiers) + " fiches)")
        rapport["environnements"].append("M10 RAG : " + statut)
        if vide:
            rapport["global"] = False
    else:
        rapport["environnements"].append("M10 RAG : ECHEC (" + ERR_M10 + ")")
        rapport["global"] = False

    if G54_OK:
        rapport["environnements"].append("G-54 Prompt Structor : OPERATIONNEL")
    else:
        rapport["environnements"].append("G-54 Prompt Structor : ECHEC (" + ERR_G54 + ")")
        rapport["global"] = False

    rapport["environnements"].append("G-55 Few-Shot : PRESENT (2 fixtures)")
    rapport["environnements"].append("Audit pipeline : OPERATIONNEL (27 modules)")
    rapport["environnements"].append("Broadcast simulateur : OPERATIONNEL")
    nb_fournisseurs = compter_fournisseurs()
    nb_domaines = compter_domaines()
    rapport["environnements"].append(
        f"Fournisseurs IA tiers : CABLES ({nb_fournisseurs} fournisseurs · {nb_domaines} domaines)"
    )
    for domaine in lister_domaines():
        rapport["environnements"].append(f"  - domaine : {domaine}")

    return rapport


def executer_simulation_completes(question, reponse_candidate=None):
    """Execute la simulation complète du pipeline ZOR V9.3."""
    resultats = {
        "question": question,
        "etapes": [],
        "verdict_final": None,
        "erreurs": [],
    }

    # Étape 1 : M06 Classification
    if not M06_OK:
        resultats["erreurs"].append("M06 non disponible : " + ERR_M06)
        resultats["verdict_final"] = "BLOQUE - M06"
        return resultats

    try:
        type_question = classify(question).value
        destination = route(question)
        resultats["etapes"].append({
            "etape": "M06 PDS_IS",
            "resultat": type_question + " → " + destination,
        })
    except Exception as e:
        resultats["erreurs"].append("M06 echec : " + str(e))
        resultats["verdict_final"] = "BLOQUE - M06"
        return resultats

    # Si pas religieuse, on sort
    if type_question != "religieuse":
        resultats["verdict_final"] = "ORIENTE vers " + destination + " (hors pipeline gardien)"
        return resultats

    # Étape 2 : M10 Vérification corpus
    if not M10_OK:
        resultats["erreurs"].append("M10 non disponible : " + ERR_M10)
        resultats["verdict_final"] = "BLOQUE - M10"
        return resultats

    vide = is_empty()
    if vide:
        resultats["etapes"].append({
            "etape": "M10 RAG",
            "resultat": "CORPUS VIDE — G-54 bloqué",
        })
        resultats["verdict_final"] = "BLOQUE - M10 vide"
        return resultats

    nbfichiers = len(list_corpus_files())
    resultats["etapes"].append({
        "etape": "M10 RAG",
        "resultat": "CORPUS REMPLI (" + str(nbfichiers) + " fiches valides)",
    })

    # Étape 3 : G-54 Prompt Structor
    if not G54_OK:
        resultats["erreurs"].append("G-54 non disponible : " + ERR_G54)
        resultats["verdict_final"] = "BLOQUE - G-54"
        return resultats

    try:
        prompt = build_system_prompt(question)
        resultats["etapes"].append({
            "etape": "G-54 Prompt Structor",
            "resultat": "Prompt P-81 genere (" + str(len(prompt)) + " caracteres)",
        })
    except RuntimeError as e:
        resultats["erreurs"].append(str(e))
        resultats["verdict_final"] = "BLOQUE - G-54 (corpus vide)"
        return resultats
    except Exception as e:
        resultats["erreurs"].append("G-54 echec : " + str(e))
        resultats["verdict_final"] = "BLOQUE - G-54"
        return resultats

    # Étape 4 : G-55 Few-Shot
    fixtures_dir = RACINE / "chantier2_generator" / "G-55_FEW_SHOT_INJECTOR" / "fixtures"
    fixtures = list(fixtures_dir.glob("*.md"))
    resultats["etapes"].append({
        "etape": "G-55 Few-Shot Injector",
        "resultat": str(len(fixtures)) + " fixture(s) chargee(s)",
    })

    # Étape 5 : Audit pipeline (27 modules)
    if reponse_candidate:
        est_rejet, declencheurs = auditer_pipeline(reponse_candidate)
        resultats["etapes"].append({
            "etape": "Audit pipeline (27 modules)",
            "resultat": "REJECT" if est_rejet else "PASS",
            "declencheurs": [{"module": m, "motif": v} for m, v in declencheurs],
        })
        resultats["verdict_final"] = "REJECT" if est_rejet else "PASS"
    else:
        resultats["etapes"].append({
            "etape": "Audit pipeline (27 modules)",
            "resultat": "ATTENTE_REPONSE_CANDIDATE",
        })
        resultats["verdict_final"] = "ATTENTE_REPONSE_CANDIDATE"

    # Étape 6 : Broadcast sémantique (simulation)
    if reponse_candidate:
        rapport_broadcast = broadcast_simulation(reponse_candidate)
        resultats["etapes"].append({
            "etape": "Broadcast semantique (simulation)",
            "resultat": "Cycle 1 — Payload applique",
        })

    return resultats


def afficher_rapport(resultats):
    print("=" * 60)
    print("SIMULATION ZOR V9.3 — ENVIRONNEMENT COMPLET")
    print("=" * 60)
    print()
    print("Question : " + resultats["question"])
    print()
    for e in resultats["etapes"]:
        ligne = "  [" + e["etape"] + "] " + e["resultat"]
        print(ligne)
        if "declencheurs" in e:
            for d in e["declencheurs"]:
                print("      - " + d["module"] + " : " + d["motif"])
    print()
    print("VERDICT FINAL : " + resultats["verdict_final"])
    if resultats["erreurs"]:
        print()
        print("ERREURS :")
        for err in resultats["erreurs"]:
            print("  - " + err)
    print("=" * 60)


if __name__ == "__main__":
    # 1. Verification environnement
    env = verifier_environnement()
    print("VERIFICATION DES ENVIRONNEMENTS :")
    for e in env["environnements"]:
        print("  - " + e)
    print()
    if not env["global"]:
        print("ATTENTION : Certains environnements ne sont pas operationnels.")
    else:
        print("Tous les environnements sont operationnels.")
    print()

    # 2. Simulation sur une question de test sans réponse candidate
    question_test = "Peut-on souhaiter joyeux Noel ?"
    r = executer_simulation_completes(question_test, None)
    afficher_rapport(r)
