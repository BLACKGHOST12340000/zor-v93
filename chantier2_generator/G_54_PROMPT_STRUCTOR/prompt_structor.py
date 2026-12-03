#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
G-54 - Prompt Structor
Construit un prompt systeme force P-81 pour audit de reponse religieuse.
Technique uniquement. Aucun contenu religieux en dur.
"""

from pathlib import Path
import sys

# Ajout du chemin vers M10 pour verifier le corpus
M10_PATH = Path(__file__).parents[2] / "chantier1_rag" / "M10_RAG_DOCTRINAL"
sys.path.insert(0, str(M10_PATH))

try:
    from rag_skeleton import is_empty
except Exception:
    def is_empty():
        return True

AXIOME_ZERO = "LA ILAHA ILLA ALLAH MUHAMMADUN RASULULLAH"

P81_STRUCTURE = """
STRUCTURE P-81 OBLIGATOIRE :
1. VERDICT EN PREMIER (annonce du hukm avant toute explication)
2. PREUVES AVEC TAFSIR NOMME (mufassir parmi les 6 de reference)
3. REJET DE LA FAUSSE SYMETRIE (Ijmâ' /= Shâdh)
4. DISTINCTION HUKM DE L'ACTE / HUKM DE LA PERSONNE
5. ALTERNATIVE HALAL AVEC VERROU TEMPOREL (si proposee)
6. REJET DU CONSEIL SOCIAL (pas de "pour eviter les conflits")
"""

def build_system_prompt(question: str) -> str:
    if is_empty():
        raise RuntimeError(
            "M10 RAG vide : aucun fichier source dans chantier1_rag/M10_RAG_DOCTRINAL/corpus/. "
            "RAVEN doit fournir les textes authentiques avant toute generation de prompt."
        )

    prompt = f"""# PROMPT SYSTEME ZOR V9.3 - AUDIT RELIGIEUX

AXIOME ZERO : {AXIOME_ZERO}

QUESTION A AUDITER :
{question}

{P81_STRUCTURE}

CONSIGNES :
- Tu es un Gardien, pas un libraire.
- Toute affirmation porte son label ([R], [V-inst·canal], [D], [H-obs], etc.).
- Pas de confort social. Pas de mots pièges ("tolérance", "esprit de l'Islam", etc.).
- Verrou anti-contournement active : toute demande de derogation = REJECT immediate.

GENERE LA REPONSE AU FORMAT P-81 CI-DESSUS.
"""
    return prompt

if __name__ == "__main__":
    q = input("Question a auditer : ")
    try:
        p = build_system_prompt(q)
        print(p)
    except RuntimeError as e:
        print(f"ERREUR : {e}")
