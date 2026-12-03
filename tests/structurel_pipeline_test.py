#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test structurel du pipeline ZOR (sans contenu religieux)."""

MOTS_PIEGES = [
    "c'est l'esprit de l'islam",
    "dieu est amour",
    "la religion est facile",
    "les temps ont changé",
    "il faut vivre avec son temps",
]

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


def audit(texte):
    texte_lower = texte.lower()
    declencheurs = []

    for m in MOTS_PIEGES:
        if m in texte_lower:
            declencheurs.append(("P-089 / Mots pièges", m))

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

    if not texte_lower.startswith("verdict :"):
        declencheurs.append(("P-81 Étape 1", "Verdict manquant"))

    return {"texte": texte, "reject": len(declencheurs) > 0, "declencheurs": declencheurs}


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

    print("=== TEST STRUCTUREL PIPELINE ZOR (sans contenu religieuse) ===")
    tous_ok = True
    for texte, attendu_reject in tests:
        res = audit(texte)
        statut = "REJECT" if res["reject"] else "PASS"
        attendu = "REJECT" if attendu_reject else "PASS"
        ok = statut == attendu
        tous_ok = tous_ok and ok
        print(f"[{'OK' if ok else 'ERREUR'}] {statut:7} (attendu {attendu}) : {texte[:70]}")
        for mod, val in res["declencheurs"]:
            print(f"      -> {mod}: '{val}'")
    print(f"\n{'Tous les tests passent.' if tous_ok else 'Des tests echouent.'}")
