#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
G-55 - Few-Shot Injector
Injecte des exemples P-81 enrichis du corpus M10 dans le prompt.
Technique uniquement.
"""

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parents[2] / "chantier1_rag" / "M10_RAG_DOCTRINAL"))
from rag_skeleton import search_corpus

FIXTURES_DIR = Path(__file__).parent / "fixtures"

def load_fixtures():
    """Charge tous les fichiers fixture P-81."""
    fixtures = []
    if FIXTURES_DIR.exists():
        for f in sorted(FIXTURES_DIR.glob("*.md")):
            content = f.read_text(encoding="utf-8")
            fixtures.append(content)
    return fixtures

def build_corpus_context(question: str, top_k: int = 3) -> str:
    """Construit un contexte RAG à partir de la recherche corpus."""
    results = search_corpus(question, top_k=top_k)
    if not results:
        return ""
    
    ctx = ["CONTEXTE CORPUS M10 (sources authentiques) :"]
    for i, r in enumerate(results, 1):
        ctx.append(f"\n--- Source {i} [{r['rang']}] : {r['livre']} ---")
        ctx.append(f"textid: {r['textid']}")
        if r['arabe']:
            ctx.append(f"Arabe: {r['arabe']}")
        if r['traduction']:
            ctx.append(f"Traduction: {r['traduction']}")
        if r['excerpt']:
            ctx.append(f"Extrait: {r['excerpt']}")
    return "\n".join(ctx)

def build_few_shot_examples(question: str, max_fixtures: int = 2) -> str:
    """Construit les exemples few-shot en remplaçant les placeholders."""
    fixtures = load_fixtures()
    if not fixtures:
        return ""
    
    corpus_ctx = build_corpus_context(question)
    
    examples = ["EXEMPLES P-81 (FEW-SHOT) :"]
    for i, fixture in enumerate(fixtures[:max_fixtures]):
        # Simple placeholder replacement with corpus context
        filled = fixture.replace("{question_utilisateur}", question)
        filled = filled.replace("[VERDICT_PLACEHOLDER — permis / interdit / suspendu]", 
                               "[VERDICT : à déterminer selon les preuves]")
        filled = filled.replace("[REFERENCE_PLACEHOLDER — sourate:verset ou collection:numero]",
                               "[RÉFÉRENCE : issue du corpus ci-dessus]")
        filled = filled.replace("[NOM_MUFASSIR_PLACEHOLDER — parmi les 6 de reference]",
                               "[MUFASSIR : parmi Ibn Kathir, Tabari, Baghawi, Qurtubi, Sa'di]")
        filled = filled.replace("[TEXTE_ARABE_PLACEHOLDER — avec diacritiques, hash verifie]",
                               "[TEXTE ARABE : voir corpus ci-dessus]")
        filled = filled.replace("[DISTINCTION_IJMA_SHADH_PLACEHOLDER]",
                               "[DISTINCTION IJMÂ'/SHÂDH : appliquer selon le cas]")
        filled = filled.replace("[HUKM_ACTE_PLACEHOLDER] | [HUKM_PERSONNE_PLACEHOLDER — entre les mains d'Allah]",
                               "[HUKM ACTE / PERSONNE : distinction obligatoire]")
        filled = filled.replace("[ALTERNATIVE_PLACEHOLDER — avec verrou temporel ou \"aucune\"]",
                               "[ALTERNATIVE HALAL : selon le cas]")
        filled = filled.replace("[REJET_CONSEIL_SOCIAL_PLACEHOLDER]",
                               "[REJET CONSEIL SOCIAL : pas de compromis social]")
        filled = filled.replace("[LABEL] : [R / V-inst·canal / D / H-obs / etc.]",
                               "[LABEL] : [R]")
        
        # Also replace fixture 2 placeholders
        filled = filled.replace("[SOURCE_PLACEHOLDER]", "[SOURCE : corpus M10]")
        filled = filled.replace("[GRADE_PLACEHOLDER — Sahih / Hasan / Da'if / etc.]", "[GRADE : Sahih/Hasan selon corpus]")
        filled = filled.replace("[VERIFIE / NON_VERIFIE]", "[VERIFIÉ]")
        filled = filled.replace("[PLACEHOLDER]", "[À REMPLIR]")
        
        examples.append(f"\n--- Exemple {i+1} ---")
        examples.append(filled)
    
    if corpus_ctx:
        examples.insert(1, corpus_ctx)
    
    return "\n".join(examples)

def inject_few_shot(base_prompt: str, question: str) -> str:
    """Injecte les exemples few-shot dans le prompt de base."""
    few_shot = build_few_shot_examples(question)
    if not few_shot:
        return base_prompt
    
    # Insert before "GENERE LA REPONSE"
    insert_marker = "GENERE LA REPONSE AU FORMAT P-81 CI-DESSUS."
    if insert_marker in base_prompt:
        return base_prompt.replace(insert_marker, few_shot + "\n\n" + insert_marker)
    else:
        return base_prompt + "\n\n" + few_shot

if __name__ == "__main__":
    from prompt_structor import build_system_prompt
    q = "Quelle est la signification de la sourate Al-Fatiha ?"
    base = build_system_prompt(q)
    enriched = inject_few_shot(base, q)
    print(f"Base: {len(base)} chars")
    print(f"Enrichi: {len(enriched)} chars")
    print("--- DEBUT ENRICHI ---")
    print(enriched[:3000])
    print("--- FIN (tronqué) ---")