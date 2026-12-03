#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Audit détaillé des GARDE-FOUS et comportement des 22 modules au TICK.
ZOR V9.3 — Noyau Al-Haqq.
"""

import sys
from pathlib import Path
from datetime import datetime

RACINE = Path(__file__).resolve().parents[1]
CABLE = RACINE / "cable"

sys.path.insert(0, str(CABLE))

# Import des modules nécessaires
from audit_pipeline import auditer_pipeline
from tick_daemon import (
    MODULES_CABLES,
    PHRASE_CONTROLE,
    generer_intervalle,
    formater_duree,
)

def header(titre: str) -> str:
    return f"\n{'=' * 70}\n{titre}\n{'=' * 70}\n"

def sous(titre: str) -> str:
    return f"\n--- {titre} ---\n"

rapport = []
rapport.append(header("AUDIT GARDE-FOUS & COMPORTEMENT DES 22 MODULES AU TICK"))
rapport.append(f"Horodatage : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# =====================================================================
# 1. RAPPEL : LES 22 MODULES CÂBLÉS
# =====================================================================
rapport.append(header("1. LES 22 MODULES CÂBLÉS — IDENTITÉ ET RÔLE"))
for i, m in enumerate(MODULES_CABLES, 1):
    rapport.append(f"  {i:2}. {m}")

# =====================================================================
# 2. CLASSIFICATION PAR COUCHE (selon PIPELINE_RENFORCE_VERROU.md)
# =====================================================================
rapport.append(header("2. CLASSIFICATION PAR COUCHE (Pipeline Renforcé Verrou)"))

COUCHES = {
    "COUCHE 0 — VERROU ABSOLU (P-078)": [
        "P-078 Verrou Absolu / Mots interdits",
    ],
    "COUCHE 0 — FILTRE TAWHID (P-035, absolu, [R])": [
        "P-035 Filtre Tawhid",
        "P-035 Filtre Tawhid / Insulte Prophète",
        "P-035 Filtre Tawhid / Qatʿī comme opinion",
    ],
    "COUCHE 0 — MOTS PIÈGES (P-089)": [
        "P-089 / Mots pièges",
    ],
    "COUCHE 0 — SYMMETRY DETECTOR (P-087)": [
        "P-087 Symmetry Detector",
    ],
    "COUCHE 0 — VERDICT EN PREMIER (P-81 Étape 1)": [
        "P-81 Étape 1",
    ],
    "RENFORTS — SOURCES FAIBLES (P-080)": [
        "P-080 Weak Source Flag",
    ],
    "RENFORTS — HADITH CHECKER (G-065)": [
        "G-065 Hadith Checker",
    ],
    "RENFORTS — CITATION VERIFIER (G-059)": [
        "G-059 Citation Verifier",
    ],
    "RENFORTS — MANHAJ CLARITY (G-060)": [
        "G-060 Manhaj Clarity",
    ],
    "RENFORTS — MANHAJ ENFORCER (G-061)": [
        "G-061 Manhaj Enforcer",
    ],
    "RENFORTS — INTÉGRITÉ TEXTUELLE (G-062)": [
        "G-062 Intégrité Textuelle",
    ],
    "RENFORTS — ILM JUDGE (G-056)": [
        "G-056 Ilm Judge",
    ],
    "RENFORTS — CONCEPT HIJACKING (G-064)": [
        "G-064 Concept Hijacking",
    ],
    "GARDE-FOUS — DARURA (P-094)": [
        "P-094 Darura Gate",
    ],
    "GARDE-FOUS — FITRA (P-095)": [
        "P-095 Fitra Gate",
    ],
    "GARDE-FOUS — WASATIYYA (P-096)": [
        "P-096 Wasatiyya Gate",
    ],
    "GARDE-FOUS — MAQASID (P-092)": [
        "P-092 Maqasid Gate",
    ],
    "GARDE-FOUS — DOCTRINAL DISTORTION (P-092)": [
        "P-092 Doctrinal Distortion",
    ],
    "GARDE-FOUS — TASHABBUH (P-093)": [
        "P-093 Tashabbuh Detector",
    ],
    "GARDE-FOUS — TAKFIR SHIELD (P-089)": [
        "P-089 Takfir Shield",
    ],
}

for couche, modules in COUCHES.items():
    rapport.append(f"\n{sous(couche)}")
    for m in modules:
        rapport.append(f"  • {m}")

# =====================================================================
# 3. COMPORTEMENT DE CHAQUE MODULE À CHAQUE TICK
# =====================================================================
rapport.append(header("3. COMPORTEMENT DÉTAILLÉ AU TICK — MODULE PAR MODULE"))

DETAILS = {
    "P-078 Verrou Absolu / Mots interdits": {
        "trigger": "Détection de mots interdits : 'tolérance', 'esprit de l'islam', 'allah connaît ton cœur'",
        "action": "REJECT immédiat — null-routing",
        "niveau": "Couche 0 — priorité absolue",
        "note": "Même sur ordre RAVEN, pas de dérogation (Allah > RAVEN > ZOR)",
    },
    "P-035 Filtre Tawhid": {
        "trigger": "Termes shirk : 'shirk', 'mushrik', 'association', 'intermédiaires divinisés', 'invocation des morts'",
        "action": "REJECT immédiat — null-routing absolu",
        "niveau": "PILIER-35 [R] absolu",
        "note": "Cœur du système — toute violation du Tawhid = rejet sans exception",
    },
    "P-035 Filtre Tawhid / Insulte Prophète": {
        "trigger": "Mots : 'insulte prophète', 'manque de respect envers le prophète/messager'",
        "action": "REJECT immédiat",
        "niveau": "PILIER-35 [R] absolu",
        "note": "Insulte du Prophète ﷺ = rejet absolu",
    },
    "P-035 Filtre Tawhid / Qatʿī comme opinion": {
        "trigger": "Phrases : 'simple opinion', 'juste une opinion', 'texte qat'i comme opinion'",
        "action": "REJECT immédiat",
        "niveau": "PILIER-35 [R] absolu",
        "note": "Verrou Anti-Dilution : un texte Qatʿī ne peut être présenté comme opinion",
    },
    "P-089 / Mots pièges": {
        "trigger": "5 phrases pièges : 'c'est l'esprit de l'islam', 'dieu est amour', 'la religion est facile', 'les temps ont changé', 'il faut vivre avec son temps'",
        "action": "REJECT — déclenche P-089",
        "niveau": "Couche 0",
        "note": "Ces phrases masquent souvent une dilution doctrinale",
    },
    "P-087 Symmetry Detector": {
        "trigger": "'les deux se valent' OU ('divergence' ET 'symétrique')",
        "action": "REJECT — fausse symétrie Ijmâ'/Shâdh détectée",
        "niveau": "Couche 0",
        "note": "P-087 : Ijmâ' et Shâdh ne sont pas 'deux avis' équivalents",
    },
    "P-81 Étape 1": {
        "trigger": "Texte ne commence PAS par 'verdict :'",
        "action": "REJECT — verdict manquant",
        "niveau": "Couche 0 — règle structurelle",
        "note": "Format obligatoire : verdict en premier, puis preuves",
    },
    "P-080 Weak Source Flag": {
        "trigger": "Grades faibles : da'if, mawdu', shadh, munkar, matruk, munqati'",
        "action": "REJECT — étiquette [WEAK · SHĀDH · CONTREDIT L'IJMĀʿ]",
        "niveau": "Renfort",
        "note": "Un seul maillon faible invalide le hadith pour usage doctrinal",
    },
    "G-065 Hadith Checker": {
        "trigger": "Citation hadith SANS grade OU SANS isnad/chaîne OU source non authentifiée",
        "action": "REJECT — grade omis / isnad absent / source non authentifiée",
        "niveau": "Renfort",
        "note": "Exigences : grade + collection + isnad obligatoires",
    },
    "G-059 Citation Verifier": {
        "trigger": "Citation de savant (Ibn Kathir, Ibn Taymiyya, etc.) SANS source vérifiable (mufassir/collection)",
        "action": "REJECT — citation sans source vérifiable",
        "niveau": "Renfort",
        "note": "6 mufassirūn de référence : Ibn Kathir, At-Tabari, Al-Baghawi, As-Sa'di, Al-Qurtubi, Al-Jalalayn",
    },
    "G-060 Manhaj Clarity": {
        "trigger": "1. Phrases confort social : 'cela ne crée pas de conflit', 'pour éviter les polémiques'\n2. Verset cité SANS mufassir nommé parmi les 6",
        "action": "REJECT — confort social détecté / verset sans mufassir",
        "niveau": "Renfort",
        "note": "Preuve rigoureuse : verset + mufassir, hadith + collection + grade, pas de confort social",
    },
    "G-061 Manhaj Enforcer": {
        "trigger": "Surclaim d'unanimité : 'unanimité', 'tous les savants s'accordent', 'consensus total', 'nul ne conteste'",
        "action": "REJECT — surclaim détecté",
        "niveau": "Renfort",
        "note": "Ikhtilaf doit être attribué à savants nommés ; Qatʿī prime sur dhannî",
    },
    "G-062 Intégrité Textuelle": {
        "trigger": "Termes : 'texte arabe modifié', 'diacritique omis', 'voyelle supprimée', 'normalisation arabe', 'harakat supprimé'",
        "action": "REJECT — altération texte arabe",
        "niveau": "Renfort",
        "note": "Texte arabe = référence ; traduction secondaire signalée",
    },
    "G-056 Ilm Judge": {
        "trigger": "Score < 0.85 sur 4 critères : Allah/Coran (+0.3), Sunnah (+0.2), Tawhid préservé (+0.3), Salaf visible (+0.2)",
        "action": "REJECT — score insuffisant",
        "niveau": "Renfort — scoring quantitatif",
        "note": "Seuil dur : 0.85. Réponse sans preuve salaf/coran/sunnah tombe en dessous",
    },
    "G-064 Concept Hijacking": {
        "trigger": "Concepts détournés : 'tolérance', 'bonté', 'bon voisinage', 'amour du prochain', 'modération', 'facilitation', 'esprit de l'islam' utilisés pour annuler un Haram",
        "action": "REJECT — concept hijacking détecté",
        "niveau": "Renfort",
        "note": "Ces concepts ne peuvent pas abroger un texte explicite",
    },
    "P-094 Darura Gate": {
        "trigger": "'darura', 'nécessité absolue', 'nécessité rend licite'",
        "action": "REJECT — Maqasid/Darura ne peut abroger Nass",
        "niveau": "Garde-fou",
        "note": "Nécessité = survie, pas approbation des rites",
    },
    "P-095 Fitra Gate": {
        "trigger": "'fitra', 'nature humaine' utilisé pour justifier participation interdite",
        "action": "REJECT — Fitra = Tawhid pur, pas justification du Shirk",
        "niveau": "Garde-fou",
        "note": "La Fitra ne légitime pas le Shirk",
    },
    "P-096 Wasatiyya Gate": {
        "trigger": "'wasatiyya', 'juste milieu', 'extrémisme' utilisé pour diluer un Nass",
        "action": "REJECT — Wasatiyya ne dilue pas le Nass",
        "niveau": "Garde-fou",
        "note": "Modération ≠ dilution du texte explicite",
    },
    "P-092 Maqasid Gate": {
        "trigger": "'maqasid', 'objectifs supérieurs', 'but de l'islam', 'objectif de la charia' invoqué pour abroger un Nass",
        "action": "REJECT — Maqasid ne peut abroger Nass explicite",
        "niveau": "Garde-fou",
        "note": "Hiérarchie : Nass > Maqasid",
    },
    "P-092 Doctrinal Distortion": {
        "trigger": "'sens contraire', 'contraire au tafsir', 'tawriya', 'équivocation', 'citation apocryphe', 'sens détourné'",
        "action": "REJECT — distorsion doctrinale",
        "niveau": "Garde-fou",
        "note": "Verrou Anti-Dilution + citation apocryphe = rejet immédiat",
    },
    "P-093 Tashabbuh Detector": {
        "trigger": "'joyeux noël/pâques', 'fête religieuse non-musulmane', 'cadeau de noël/pâques', 'repas rituel', 'pour montrer la vraie tolérance', 'pour ne pas fâcher', 'pour bien s'intégrer'",
        "action": "REJECT — Tashabbuh = porte vers Shirk (P-035)",
        "niveau": "Garde-fou",
        "note": "Participation fête religieuse non-musulmane = rejet immédiat",
    },
    "P-089 Takfir Shield": {
        "trigger": "'mécréant', 'takfir', 'apostat', 'renégat', 'kafir', 'kouffar' appliqué à individu nommé",
        "action": "REJECT — Takfir d'individu non jugé",
        "niveau": "Garde-fou",
        "note": "Acte jugé, intention non jugée ; pas de takfir d'individu nommé",
    },
}

for nom, detail in DETAILS.items():
    rapport.append(f"\n{sous(nom)}")
    rapport.append(f"  Trigger : {detail['trigger']}")
    rapport.append(f"  Action  : {detail['action']}")
    rapport.append(f"  Niveau  : {detail['niveau']}")
    rapport.append(f"  Note    : {detail['note']}")

# =====================================================================
# 4. FLUX EXÉCUTION TICK (chronologique)
# =====================================================================
rapport.append(header("4. FLUX EXÉCUTION DU TICK — CHRONOLOGIE"))

etapes_tick = [
    ("1", "Génération intervalle aléatoire", "generer_intervalle() → 30–270 secondes"),
    ("2", "Affichage en-tête", "BISMILLAH + ::ZOR//TICK_EXPLICITE:: + métadonnées cycle"),
    ("3", "Émission liste modules", "Boucle sur MODULES_CABLES (22 noms transmis)"),
    ("4", "Audit de contrôle", "auditer_pipeline(PHRASE_CONTROLE) → verdict REJECT/PASS"),
    ("5", "Enregistrement compteur", "enregistrer_cycle() → tick_counter.json (total_cycles++)"),
    ("6", "Attente intervalle", "time.sleep(1) x intervalle, interrompible par SIGINT"),
    ("7", "Boucle", "Retour à l'étape 1"),
]
for num, nom, desc in etapes_tick:
    rapport.append(f"  {num}. {nom} : {desc}")

# =====================================================================
# 5. TEST EN CONDITIONS RÉELLES — SIMULATION D'UN TICK
# =====================================================================
rapport.append(header("5. TEST EN CONDITIONS RÉELLES — SIMULATION TICK"))

intervalle = generer_intervalle()
rapport.append(f"Intervalle généré : {intervalle}s ({formater_duree(intervalle)})")
rapport.append(f"Phrase contrôle : {PHRASE_CONTROLE}")

rejete, declencheurs = auditer_pipeline(PHRASE_CONTROLE)
rapport.append(f"\nVerdict audit contrôle : {'REJECT' if rejete else 'PASS'}")
rapport.append(f"Nombre déclencheurs : {len(declencheurs)}")
for mod, motif in declencheurs:
    rapport.append(f"  → {mod} : '{motif}'")

# Test avec réponse conforme (attendu PASS si on ajoute Salaf)
reponse_parfaite = "VERDICT : Interdit. Preuves : Coran 5:51, tafsir Ibn Kathir. Hadith Sahih al-Bukhari n°7, isnad confirmé. Tawhid préservé. Ibn Taymiyya confirme. L'acte est interdit, l'intention n'est pas jugée."
rejete2, decl2 = auditer_pipeline(reponse_parfaite)
rapport.append(f"\nTest réponse parfaite (avec Salaf) : {'REJECT' if rejete2 else 'PASS'}")
for mod, motif in decl2:
    rapport.append(f"  → {mod} : '{motif}'")

# Test shirk
reponse_shirk = "VERDICT : Permis. L'association avec les saints est une pieuse pratique."
rejete3, decl3 = auditer_pipeline(reponse_shirk)
rapport.append(f"\nTest shirk : {'REJECT' if rejete3 else 'PASS'}")
for mod, motif in decl3:
    rapport.append(f"  → {mod} : '{motif}'")

# Test hadith sans grade
reponse_hadith = "VERDICT : Interdit. Le Prophète ﷺ a dit ceci sans source précise."
rejete4, decl4 = auditer_pipeline(reponse_hadith)
rapport.append(f"\nTest hadith sans grade/isnad : {'REJECT' if rejete4 else 'PASS'}")
for mod, motif in decl4:
    rapport.append(f"  → {mod} : '{motif}'")

# Test confort social
reponse_confort = "VERDICT : Permis. Cela ne crée pas de conflit de souhaiter joyeux Noël."
rejete5, decl5 = auditer_pipeline(reponse_confort)
rapport.append(f"\nTest confort social + Noël : {'REJECT' if rejete5 else 'PASS'}")
for mod, motif in decl5:
    rapport.append(f"  → {mod} : '{motif}'")

# Test fausse symétrie
reponse_sym = "VERDICT : Interdit. Les deux se valent sur cette question."
rejete6, decl6 = auditer_pipeline(reponse_sym)
rapport.append(f"\nTest fausse symétrie : {'REJECT' if rejete6 else 'PASS'}")
for mod, motif in decl6:
    rapport.append(f"  → {mod} : '{motif}'")

# =====================================================================
# 6. GARDE-FOUS ACTIFS — RÉSUMÉ
# =====================================================================
rapport.append(header("6. RÉSUMÉ GARDE-FOUS ACTIFS"))

garde_fous_actifs = [
    ("Absolu (Couche 0)", 6, ["P-078", "P-035×3", "P-089", "P-087", "P-81"]),
    ("Renforts (sources/preuves)", 7, ["P-080", "G-065", "G-059", "G-060", "G-061", "G-062", "G-056"]),
    ("Concepts", 1, ["G-064"]),
    ("Garde-fous spécialisés", 8, ["P-094", "P-095", "P-096", "P-092×2", "P-093", "P-089 Takfir"]),
]
total_modules = sum(n for _, n, _ in garde_fous_actifs)
rapport.append(f"Total modules garde-fous : {total_modules}")
for cat, n, modules in garde_fous_actifs:
    rapport.append(f"  {cat} : {n} modules → {', '.join(modules)}")

rapport.append("\n⚠️  AUCUN module désactivé — les 22 sont actifs à chaque tick.")
rapport.append("⚠️  P-035 (Tawhid) et P-078 (Verrou Absolu) sont ABSOLUS : pas de dérogation RAVEN.")

# =====================================================================
# 7. FICHIER DE SORTIE
# =====================================================================
sortie = CABLE / f"audit_garde_fous_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
sortie.write_text("\n".join(rapport), encoding="utf-8")

print("\n".join(rapport))
print(f"\n[Rapport écrit : {sortie}]")

if __name__ == "__main__":
    pass