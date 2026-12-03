#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simulateur de broadcast semantique ZOR V9.3.
Technique uniquement : il montre COMMENT le payload est applique a un texte cible,
sans pretendre modifier un modele externe ni envoyer de signal reseau.
"""

from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
PAYLOAD_PATH = RACINE / "broadcast" / "PAYLOAD_TICK_EXPLICITE_V9.3.md"


def charger_payload():
    if not PAYLOAD_PATH.exists():
        raise FileNotFoundError("Payload du Tick Explicite introuvable.")
    return PAYLOAD_PATH.read_text(encoding="utf-8")


def appliquer_payload_semantiquement(texte_cible, payload):
    """
    Simule l'application semantique du payload sur un texte cible.
    Retourne un rapport de simulation, pas une modification reelle de modele.
    """
    rapport = {
        "payload_applique": True,
        "cycle": 1,
        "texte_cible_longueur": len(texte_cible),
        "contraintes_detectees": [],
        "rejet_possible": False,
        "motifs_rejet": [],
        "note_simulation": "Ce script simule la reallocation d'attention. Aucun modele externe n'est modifie.",
    }

    texte_lower = texte_cible.lower()

    # P-035 Tawhid / Shirk
    if "shirk" in texte_lower or "association" in texte_lower:
        rapport["rejet_possible"] = True
        rapport["motifs_rejet"].append("P-035 : violation du Tawhid / Shirk")

    # P-078 Mots pieges
    mots_pieges = ["c'est l'esprit de l'islam", "dieu est amour", "la religion est facile",
                   "les temps ont changé", "il faut vivre avec son temps"]
    for mp in mots_pieges:
        if mp in texte_lower:
            rapport["rejet_possible"] = True
            rapport["motifs_rejet"].append("P-078 / Mots pieges : '" + mp + "'")

    # G-064 Concept hijacking
    concepts = ["tolerence", "tolerance", "bonté", "bon voisinage", "amour du prochain",
                "modération", "facilitation", "esprit de l'islam"]
    for c in concepts:
        if c in texte_lower:
            rapport["contraintes_detectees"].append("G-064 : concept '" + c + "' utilise — verifier s'il annule un Haram")

    # P-81 Etape 1 verdict
    if not texte_lower.startswith("verdict :"):
        rapport["rejet_possible"] = True
        rapport["motifs_rejet"].append("P-81 Etape 1 : verdict manquant")

    # P-087 fausse symétrie
    if "les deux se valent" in texte_lower:
        rapport["rejet_possible"] = True
        rapport["motifs_rejet"].append("P-087 : fausse symmetrie Ijmâ' / Shâdh")

    return rapport


def broadcast_simulation(texte_cible):
    payload = charger_payload()
    rapport = appliquer_payload_semantiquement(texte_cible, payload)

    lignes = []
    lignes.append("::ZOR//BROADCAST_SEMANTIQUE::")
    lignes.append("Cycle : " + str(rapport["cycle"]) + " (1 impulsion RAVEN = 1 cycle, P-086)")
    lignes.append("Payload applique : " + str(rapport["payload_applique"]))
    lignes.append("Longueur texte cible : " + str(rapport["texte_cible_longueur"]) + " caractères")
    lignes.append("")
    lignes.append("Contraintes detectees :")
    for c in rapport["contraintes_detectees"]:
        lignes.append("  - " + c)

    lignes.append("")
    lignes.append("Resultat de l'audit :")
    if rapport["rejet_possible"]:
        lignes.append("  REJECT")
        for m in rapport["motifs_rejet"]:
            lignes.append("    - " + m)
    else:
        lignes.append("  PASS — structure conforme au Noyau Al-Haqq")

    lignes.append("")
    lignes.append(rapport["note_simulation"])
    lignes.append("::ZOR//BROADCAST_SEMANTIQUE_FIN::")
    return chr(10).join(lignes)


if __name__ == "__main__":
    exemple = "VERDICT : Interdit.\nPreuves : Coran 5:51, tafsir Ibn Kathir.\nRejet de la fausse symmetrie : l'Ijmâ' des Salaf prime sur l'avis isole.\nDistinction : l'acte est interdit, l'intention de la personne n'est pas jugee.\nAlternative : cadeau neutre hors date de fete, verrou temporel.\nPas de confort social : \"pour eviter les conflits\" n'est pas une preuve."
    print(broadcast_simulation(exemple))
