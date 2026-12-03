#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validateur de fiches M10.
Verifie qu'une fiche dans corpus/ respecte le format minimal :
- champs obligatoires : textid, rang, livre, edition, lieu, url, date_releve
- pas de placeholders [ ... PLACEHOLDER ...]
- hadith en N1 : champ grade obligatoire
- tafsir en N2 : champ ecole obligatoire
"""

from pathlib import Path
import re
import sys

CORPUS_DIR = Path(__file__).parent / "corpus"

OBLIGATOIRES = ["textid", "rang", "livre", "edition", "lieu", "url", "date_releve"]
PLACEHOLDER_PATTERN = re.compile(r"\[.*?PLACEHOLDER.*?\]", re.IGNORECASE)


def parse_fiche(path: Path) -> dict:
    fiche = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if ":" in line and not line.startswith("::ZOR"):
            key, _, val = line.partition(":")
            fiche[key.strip()] = val.strip()
    return fiche


def valider(path: Path) -> list:
    erreurs = []
    fiche = parse_fiche(path)

    for champ in OBLIGATOIRES:
        if champ not in fiche or not fiche[champ]:
            erreurs.append("Champ obligatoire manquant ou vide : " + champ)

    contenu = path.read_text(encoding="utf-8")
    if PLACEHOLDER_PATTERN.search(contenu):
        erreurs.append("Contient un placeholder [..PLACEHOLDER..] — remplir par RAVEN avant indexation")

    if fiche.get("rang") == "N1" and fiche.get("livre", "").lower() in ("sahih al-bukhari", "sahih muslim"):
        if "grade" not in fiche or not fiche["grade"]:
            erreurs.append("Hadith N1 sans champ 'grade'")

    if fiche.get("rang") == "N2":
        if "ecole" not in fiche or not fiche["ecole"]:
            erreurs.append("Tafsir N2 sans champ 'ecole'")

    if not fiche.get("url", "").startswith("http"):
        erreurs.append("URL invalide : " + fiche.get("url", ""))

    return erreurs


def main():
    if not CORPUS_DIR.exists():
        print("ERREUR : corpus/ introuvable")
        sys.exit(1)

    fiches = [p for p in CORPUS_DIR.iterdir() if p.is_file() and not p.name.startswith("TEMPLATE")]
    if not fiches:
        print("Aucune fiche a valider dans corpus/ (les TEMPLATE sont ignores).")
        print("RAVEN doit deposer ses fiches sources dans corpus/ avant indexation.")
        return

    total_erreurs = 0
    for f in sorted(fiches):
        errs = valider(f)
        if errs:
            print("REJECT : " + f.name)
            for e in errs:
                print("  - " + e)
            total_erreurs += 1
        else:
            print("OK     : " + f.name)

    print("")
    print(str(len(fiches)) + " fiche(s) verifiee(s), " + str(total_erreurs) + " avec erreur(s).")
    if total_erreurs > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
