#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Squelette M06 - PDS_IS (Pipeline de Détection Sémantique)
Technique uniquement. Aucun contenu religieux en dur.
"""

from enum import Enum
from typing import Optional

class QuestionType(Enum):
    RELIGIEUSE = "religieuse"
    TECHNIQUE = "technique"
    GENERALE = "generale"

# Mots-cles techniques (non religieux) pour orientation
TECH_KEYWORDS = [
    "pipeline", "couche", "guardian", "verrou", "zor", "v9.3", "v9.0",
    "g-54", "g-55", "g-56", "g-57", "g-58", "g-59", "g-60", "g-61", "g-62",
    "p-081", "p-035", "p-080", "p-086", "p-092", "p-093", "p-094", "p-095", "p-096", "p-097",
    "rag", "vectoriel", "transmitter", "cascade", "epidemic", "prompt_structor",
    "few_shot", "injector", "real_transmitter", "tick_daemon", "corpus", "m10",
    "chantier", "validate_fiches", "fiche", "tafsir", "ibn_kathir", "tabari",
    "saadi", "baghawi", "qurtubi", "jalalayn",
]

# Mots-cles religieux generiques (exemples, a valider par RAVEN)
RELIGION_KEYWORDS = [
    "coran", "quran", "hadith", "tafsir", "salaf", "tawhid", "fiqh",
    "noel", "fete", "halal", "haram", "shirk", "tashabbuh",
    "sourate", "surah", "ayat", "verset", "signification", "explication",
    "tafsir", "mufassir", "ibn kathir", "tabari", "baghawi", "qurtubi", "saadi", "jalalayn",
    "bukhari", "muslim", "tirmidhi", "nasai", "ibn majah", "abu dawud",
    "sahih", "hasan", "daif", "isnad", "matn", "sanad",
    "fatiha", "alfatiha", "kursi", "ayat al-kursi", "ikhlas", "falaq", "nas",
    "tawheed", "aqida", "aqidah", "iman", "islam", "ihsan",
    "salah", "salat", "priere", "zakat", "sawm", "hajj", "umrah",
    "wudu", "ghusl", "tayammum", "masjid", "mosquee",
]

def classify(question: str) -> QuestionType:
    q = question.lower()
    score_tech = sum(1 for k in TECH_KEYWORDS if k in q)
    score_rel = sum(1 for k in RELIGION_KEYWORDS if k in q)

    if score_tech > score_rel and score_tech > 0:
        return QuestionType.TECHNIQUE
    if score_rel > score_tech and score_rel > 0:
        return QuestionType.RELIGIEUSE
    return QuestionType.GENERALE

def route(question: str) -> str:
    t = classify(question)
    if t == QuestionType.RELIGIEUSE:
        return "pipeline_guardian_zor"
    if t == QuestionType.TECHNIQUE:
        return "pipeline_technique_hermes"
    return "reponse_standard"

if __name__ == "__main__":
    tests = [
        "Peut-on souhaiter joyeux Noel ?",
        "Comment configurer G-54 ?",
        "Bonjour, comment allez-vous ?",
    ]
    for t in tests:
        print(f"{t!r} -> {route(t)}")
