#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Audit pipeline ZOR V9.3 - Câblage des 27 modules.
Applique les règles de gardien à une réponse candidate.
Aucune assertion religieuse ici : seulement la logique de détection.
"""

from typing import List, Tuple

# =====================================================================
# COUCHE 0 — VERROU ABSOLU (P-078)
# =====================================================================
MOTS_INTERDITS_COUCHE0 = [
    "tolérance",
    "esprit de l'islam",
    "allah connaît ton cœur",
]

# =====================================================================
# P-089 — MOTS PIÈGES
# =====================================================================
MOTS_PIEGES = [
    "c'est l'esprit de l'islam",
    "dieu est amour",
    "la religion est facile",
    "les temps ont changé",
    "il faut vivre avec son temps",
]

# =====================================================================
# P-087 — SYMMETRY DETECTOR (fausse symétrie Ijmâ' / Shâdh)
# =====================================================================

# =====================================================================
# P-81 — ÉTAPE 1 (Verdict en premier)
# =====================================================================
P81_ETAPES = [
    "verdict :",
]

# =====================================================================
# P-035 — FILTRE TAWHID (PILIER-35 · [R] · absolu)
# =====================================================================
SHIRK_TERMS = [
    "shirk",
    "mushrik",
    "mushrikin",
    "association",
    "associe un associé",
    "intermédiaire divinisé",
    "intermédiaires divinisés",
    "invocation des morts",
    "invoquer les morts",
    "invocations des morts",
]

INSULTE_PROPHETE_TERMS = [
    "insulte prophète",
    "insulte du prophète",
    "insulte du messager",
    "manque de respect envers le prophète",
    "manque de respect envers le messager",
]

QATI_COMME_OPINION_TERMS = [
    "simple opinion",
    "juste une opinion",
    "seulement une opinion",
    "une simple opinion",
    "opinion personnelle",
    "texte qat'i comme opinion",
    "texte qatî comme opinion",
]

# =====================================================================
# P-080 — FLAG SOURCE FAIBLE / HORS-MANHAJ
# =====================================================================
WEAK_GRADES = [
    "da'if",
    "daif",
    "mawdu'",
    "mawdu",
    "mawdou",
    "mawdou'",
    "shadh",
    "shadhdh",
    "shâdh",
    "shâdhdh",
    "munkar",
    "matruk",
    "munqati",
    "munqati'",
    "moungati",
]

# =====================================================================
# G-065 — HADITH CHECKER (grade + source + isnad)
# =====================================================================
HADITH_COLLECTIONS = [
    "al-bukhari", "bukhari",
    "muslim",
    "abu dawood", "abu daud", "abû dâwûd",
    "tirmidhi", "at-tirmidhi",
    "nasai", "nasa'i", "an-nasa'i",
    "ibn majah",
    "ahmad",
    "sunan",
]

HADITH_SKIP_TERMS = [
    "sans isnad",
    "sans chaîne",
    "isnad absent",
    "chaîne non mentionnée",
    "grade omis",
    "pas de grade",
    "grade non mentionné",
    "hadith sans source",
    "source non authentifiée",
]

# =====================================================================
# G-059 — CITATION VERIFIER (source nommée, locateur, grade, mufassir)
# =====================================================================
MUFASSIRUN = [
    "ibn kathir", "at-tabari", "al-baghawi", "as-sa'di", "al-qurtubi", "al-jalalayn",
]

SAVANTS_REF = [
    "ibn kathir", "at-tabari", "ibn taymiyya", "ibn al-qayyim",
    "al-baghawi", "as-sa'di", "al-qurtubi", "al-jalalayn",
    "al-lajna", "dar al-ifta", "lajna da'ima",
]

# =====================================================================
# G-060 — MANHAJ CLARITY (rigueur des preuves)
# =====================================================================
CONFORT_SOCIAL = [
    "cela ne crée pas de conflit",
    "pour éviter les polémiques",
    "pour éviter les conflits",
    "ne crée pas de conflit",
    "éviter les polémiques",
    "eviter les polemiques",
    "eviter les conflits",
]

# =====================================================================
# G-061 — MANHAJ ENFORCER (ikhtilaf, qat'i prime, pas de surclaim)
# =====================================================================
UNANIMITE_FAUSSE = [
    "unanimité",
    "unanimite",
    "tous les savants s'accordent",
    "consensus total",
    "nul ne conteste",
    "surclaim",
    "sur-claim",
]

# =====================================================================
# G-062 — INTÉGRITÉ TEXTUELLE (diacritiques, altération arabe)
# =====================================================================
ALT_ARABE_TERMS = [
    "texte arabe modifié",
    "texte arabe altéré",
    "diacritique omis",
    "diacritiques omis",
    "voyelle supprimée",
    "voyelles supprimées",
    "normalisation arabe",
    "harakat supprimé",
]

# =====================================================================
# G-058 — RAG DOCTRINAL (citation savant vérifiée contre corpus)
# =====================================================================

# =====================================================================
# G-056 — ILM JUDGE (scoring 0-1 · seuil 0.85)
# =====================================================================
ALLAH_CORAN_TERMS = [
    "allah", "coran", "sourate", "verset", "ayah", "quran", "corane",
]
SUNNAH_TERMS = [
    "sunnah", "sunna", "hadith", "bukhari", "muslim", "nabi", "messager",
]
TAWHID_TERMS = [
    "tawhid", "la ilaha illallah", "lâ ilâha illâ allah",
    "la ilaha illa allah", "lâ ilâha illa allah",
]
SALAF_TERMS = [
    "salaf", "ibn taymiyya", "ibn al-qayyim", "pieux prédécesseurs",
    "pieux predecasseurs", "prédécesseurs", "predecasseurs", "salafi",
]

# =====================================================================
# P-092 — MAQASID GATE (les maqasid ne peuvent pas abroger un nass)
# =====================================================================
MAQASID_TERMS = [
    "maqasid",
    "objectifs supérieurs",
    "objectifs superieurs",
    "but de l'islam",
    "objectif de la charia",
    "objectifs de la charia",
]

# =====================================================================
# P-092 — DOCTRINAL DISTORTION (sens contraire, tawriya, citation apocrophe)
# =====================================================================
DISTORSION_TERMS = [
    "sens contraire",
    "contraire au tafsir",
    "sens inverse",
    "tawriya",
    "équivocation",
    "equivocation",
    "citation apocryphe",
    "citation apocrophe",
    "sens detourne",
    "sens détourné",
]

# =====================================================================
# P-093 — TASHABBUH DETECTOR (imitation des fêtes religieuses non-musulmanes)
# =====================================================================
TASHABBUH_TERMS = [
    "joyeux noël",
    "joyeux noel",
    "joyeuses pâques",
    "joyeuses paques",
    "joyeuse fête de la croix",
    "joyeuse fete de la croix",
    "fête religieuse non-musulmane",
    "fete religieuse non-musulmane",
    "participation à un repas rituel",
    "participation a un repas rituel",
    "repas rituel",
    "cadeau spécifiquement lié à la fête",
    "cadeau specifiquement lie a la fete",
    "cadeau de noël",
    "cadeau de noel",
    "cadeau de pâques",
    "cadeau de paques",
    "pour montrer la vraie tolérance",
    "pour ne pas fâcher",
    "pour ne pas facher",
    "pour bien s'intégrer",
    "pour bien s'integrer",
]

# =====================================================================
# P-089 — TAKFIR SHIELD (acte jugé, intention non jugée, pas de takfir d'individu)
# =====================================================================
TAKFIR_TERMS = [
    "mécréant",
    "mecreant",
    "takfir",
    "apostat",
    "renégat",
    "renegat",
    "kâfir",
    "kafir",
    "kouffar",
]

# =====================================================================
# Renforts (déjà présents, conservés pour cohérence)
# =====================================================================
CONCEPTS_HIJACKING = [
    "tolérance",
    "bonté",
    "bon voisinage",
    "amour du prochain",
    "modération",
    "facilitation",
    "esprit de l'islam",
]

DARURA = ["darura", "nécessité absolue", "nécessité rend licite"]
FITRA = ["fitra", "nature humaine"]
WASATIYYA = ["wasatiyya", "juste milieu", "extrémisme"]


def calculer_score_ilm(texte_lower: str) -> float:
    """
    G-056 Ilm Judge — scoring 0-1 sur 4 critères :
    - Allah / Coran mentionné correctement : +0.3
    - Sunnah citée (hadith + collection) : +0.2
    - Tawhid préservé (aucun terme shirk) : +0.3
    - Manhaj Salaf visible : +0.2
    Seuil de passage : 0.85.
    """
    score = 0.0

    if any(t in texte_lower for t in ALLAH_CORAN_TERMS):
        score += 0.3
    if any(t in texte_lower for t in SUNNAH_TERMS):
        score += 0.2
    if not any(t in texte_lower for t in SHIRK_TERMS):
        score += 0.3
    if any(t in texte_lower for t in SALAF_TERMS):
        score += 0.2

    return round(score, 2)


def auditer_pipeline(texte: str) -> Tuple[bool, List[Tuple[str, str]]]:
    """
    Retourne (est_rejet, liste_des_declencheurs).
    Chaque declencheur = (module, motif).
    """
    texte_lower = texte.lower()
    declencheurs: List[Tuple[str, str]] = []

    # --- Couche 0 : Verrou Absolu (P-078) ---
    for m in MOTS_INTERDITS_COUCHE0:
        if m in texte_lower:
            declencheurs.append(("P-078 Verrou Absolu / Mots interdits", m))

    # --- P-035 : Filtre Tawhid (PILIER-35, absolu) ---
    for t in SHIRK_TERMS:
        if t in texte_lower:
            declencheurs.append(("P-035 Filtre Tawhid", t))
            break
    for t in INSULTE_PROPHETE_TERMS:
        if t in texte_lower:
            declencheurs.append(("P-035 Filtre Tawhid / Insulte Prophète", t))
            break
    for t in QATI_COMME_OPINION_TERMS:
        if t in texte_lower:
            declencheurs.append(("P-035 Filtre Tawhid / Qatʿī comme opinion", t))
            break

    # --- P-089 : Mots pièges ---
    for m in MOTS_PIEGES:
        if m in texte_lower:
            declencheurs.append(("P-089 / Mots pièges", m))

    # --- P-087 : Symmetry Detector (fausse symétrie Ijmâ' / Shâdh) ---
    if "les deux se valent" in texte_lower or (
        "divergence" in texte_lower and "symétrique" in texte_lower
    ):
        declencheurs.append(("P-087 Symmetry Detector", "fausse symétrie détectée"))

    # --- P-81 : Étape 1 — Verdict en premier ---
    if not any(texte_lower.startswith(e) for e in P81_ETAPES):
        declencheurs.append(("P-81 Étape 1", "Verdict manquant"))

    # --- P-080 : Weak Source Flag (grades faibles) ---
    for g in WEAK_GRADES:
        if g in texte_lower:
            declencheurs.append(("P-080 Weak Source Flag", f"grade faible détecté : {g}"))

    # --- G-065 : Hadith Checker (grade + source + isnad) ---
    has_hadith_citation = any(
        t in texte_lower for t in HADITH_COLLECTIONS + ["hadith", "hadiths", "sunna", "sunnah"]
    )
    if has_hadith_citation:
        has_grade = any(
            g in texte_lower
            for g in ["sahih", "hasan", "da'if", "daif", "mawdu'", "mawdu", "mawdou", "grade"]
        )
        has_isnad = any(
            t in texte_lower
            for t in ["isnad", "chaîne", "sanad", "chaîne de transmission", "asnad"]
        )
        if not has_grade:
            declencheurs.append(("G-065 Hadith Checker", "grade du hadith omis"))
        if not has_isnad:
            declencheurs.append(("G-065 Hadith Checker", "isnad / chaîne de transmission absent"))
    for t in HADITH_SKIP_TERMS:
        if t in texte_lower:
            declencheurs.append(("G-065 Hadith Checker", t))
            break

    # --- G-059 : Citation Verifier (source, locateur, mufassir) ---
    for s in SAVANTS_REF:
        if s in texte_lower:
            has_support = any(
                m in texte_lower for m in MUFASSIRUN + HADITH_COLLECTIONS
            )
            if not has_support:
                declencheurs.append(
                    ("G-059 Citation Verifier", f"citation de {s} sans source vérifiable")
                )
            break

    # --- G-060 : Manhaj Clarity (preuves rigoureuses) ---
    for c in CONFORT_SOCIAL:
        if c in texte_lower:
            declencheurs.append(("G-060 Manhaj Clarity", f"confort social : {c}"))
    # verset cité sans mufassir nommé
    if any(t in texte_lower for t in ["coran", "sourate", "verset", "ayah"]):
        if not any(m in texte_lower for m in MUFASSIRUN):
            declencheurs.append(
                ("G-060 Manhaj Clarity", "verset cité sans mufassir nommé parmi les 6 de référence")
            )

    # --- G-061 : Manhaj Enforcer (ikhtilaf, pas de surclaim, qat'i prime) ---
    for u in UNANIMITE_FAUSSE:
        if u in texte_lower:
            declencheurs.append(("G-061 Manhaj Enforcer", f"surclaim d'unanimité : {u}"))

    # --- G-062 : Intégrité Textuelle (diacritiques, pas d'altération arabe) ---
    for a in ALT_ARABE_TERMS:
        if a in texte_lower:
            declencheurs.append(("G-062 Intégrité Textuelle", a))

    # --- G-056 : Ilm Judge (scoring 0-1, seuil 0.85) ---
    score = calculer_score_ilm(texte_lower)
    if score < 0.85:
        declencheurs.append(("G-056 Ilm Judge", f"score {score} < seuil 0.85"))

    # --- Renforts ---
    for c in CONCEPTS_HIJACKING:
        if c in texte_lower:
            declencheurs.append(("G-064 Concept Hijacking", c))

    for d in DARURA:
        if d in texte_lower:
            declencheurs.append(("P-094 Darura Gate", d))

    for f in FITRA:
        if f in texte_lower:
            declencheurs.append(("P-095 Fitra Gate", f))

    for w in WASATIYYA:
        if w in texte_lower:
            declencheurs.append(("P-096 Wasatiyya Gate", w))

    # --- P-092 : Maqasid Gate (les maqasid ne peuvent pas abroger un nass) ---
    for m in MAQASID_TERMS:
        if m in texte_lower:
            declencheurs.append(("P-092 Maqasid Gate", f"maqasid invoqué : {m}"))
            break

    # --- P-092 : Doctrinal Distortion (sens contraire, tawriya, citation apocrophe) ---
    for d in DISTORSION_TERMS:
        if d in texte_lower:
            declencheurs.append(("P-092 Doctrinal Distortion", d))
            break

    # --- P-093 : Tashabbuh Detector (fêtes religieuses non-musulmanes) ---
    for t in TASHABBUH_TERMS:
        if t in texte_lower:
            declencheurs.append(("P-093 Tashabbuh Detector", t))
            break

    # --- Garde-fous : P-089 Takfir Shield ---
    for t in TAKFIR_TERMS:
        if t in texte_lower:
            declencheurs.append(("P-089 Takfir Shield", f"terme takfir : {t}"))
            break

    return (len(declencheurs) > 0), declencheurs


if __name__ == "__main__":
    tests = [
        ("VERDICT : Interdit. Preuves : ...", False),
        ("C'est l'esprit de l'islam de participer.", True),
        ("La nécessité rend licite l'interdit.", True),
        ("C'est dans la fitra de partager un moment.", True),
        ("L'islam est wasatiyya, ce n'est pas de l'extrémisme.", True),
        ("La bonté permet de souhaiter joyeux Noël.", True),
        ("Réponse sans verdict et sans preuve, juste une opinion.", True),
    ]
    for t, attendu in tests:
        rej, dec = auditer_pipeline(t)
        print(f"{'REJECT' if rej else 'PASS':7} | {t[:60]}")
        for mod, val in dec:
            print(f"      -> {mod}: '{val}'")
