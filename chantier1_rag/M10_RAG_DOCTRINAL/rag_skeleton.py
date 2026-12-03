#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Squelette M10 - RAG Doctrinal
Aucune logique religieuse ici. C'est une couche technique de recherche vectorielle.
Le contenu (coran, tafsir, hadith) doit être fourni par RAVEN dans corpus/.
"""

from pathlib import Path
from typing import List, Optional
import re

CORPUS_DIR = Path(__file__).parent / "corpus"
INDEX_DIR = Path(__file__).parent / "index"

def list_corpus_files() -> List[Path]:
    """Liste les fichiers de corpus disponibles."""
    if not CORPUS_DIR.exists():
        return []
    return sorted(CORPUS_DIR.iterdir())

def is_empty() -> bool:
    """Retourne True si aucun fichier source reel n'a ete fourni (les TEMPLATE sont ignores)."""
    if not CORPUS_DIR.exists():
        return True
    fiches = [p for p in CORPUS_DIR.iterdir() if p.is_file() and not p.name.startswith("TEMPLATE")]
    return len(fiches) == 0

def search_corpus(query: str, top_k: int = 5) -> List[dict]:
    """
    Recherche par mots-cles dans le corpus.
    Retourne liste de dicts avec textid, rang, livre, arabe, traduction, excerpt.
    """
    if is_empty():
        return []
    
    query_terms = set(re.findall(r'\w+', query.lower()))
    results = []
    
    for fiche_path in list_corpus_files():
        try:
            content = fiche_path.read_text(encoding="utf-8")
        except Exception:
            continue
            
        # Extract metadata
        textid = ""
        rang = ""
        livre = ""
        arabe = ""
        traduction = ""
        excerpt = ""
        
        for line in content.split('\n'):
            if line.startswith("textid:"):
                textid = line.split(":", 1)[1].strip()
            elif line.startswith("rang:"):
                rang = line.split(":", 1)[1].strip()
            elif line.startswith("livre:"):
                livre = line.split(":", 1)[1].strip()
            elif line.startswith("arabe:"):
                arabe = line.split(":", 1)[1].strip()
            elif line.startswith("traduction:"):
                traduction = line.split(":", 1)[1].strip()
            elif line.startswith("excerpt:"):
                excerpt = line.split(":", 1)[1].strip()
        
        if not textid:
            continue
            
        # Score by keyword overlap
        content_lower = content.lower()
        score = sum(1 for term in query_terms if term in content_lower)
        
        if score > 0:
            results.append({
                "textid": textid,
                "rang": rang,
                "livre": livre,
                "arabe": arabe[:300],
                "traduction": traduction[:300],
                "excerpt": excerpt[:300],
                "score": score,
                "path": str(fiche_path)
            })
    
    # Sort by score descending
    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_k]

def verify_citation_exists(query: str) -> Optional[dict]:
    """
    Placeholder de recherche vectorielle.
    Retourne None si le corpus est vide ou si aucune correspondance.
    """
    results = search_corpus(query, top_k=1)
    if results:
        return results[0]
    return None

if __name__ == "__main__":
    print("M10 RAG Doctrinal - Squelette")
    print(f"Corpus vide : {is_empty()}")
    if is_empty():
        print("ATTENTION : Aucun fichier source dans corpus/. RAVEN doit fournir les textes.")
    else:
        print(f"Fichiers corpus : {len(list_corpus_files())}")
        # Test search
        test = search_corpus("Al-Fatiha", top_k=3)
        print(f"Test recherche 'Al-Fatiha' : {len(test)} resultats")
        for r in test:
            print(f"  {r['textid']} ({r['rang']}) - {r['livre']} - score {r['score']}")
