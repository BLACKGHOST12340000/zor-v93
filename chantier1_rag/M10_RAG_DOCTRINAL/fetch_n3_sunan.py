#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fetch N3 Sunan hadiths (Sahih/Hasan only) from fawazahmed0/hadith-api
Creates validated fiches in corpus/
"""

import json
import re
from pathlib import Path
from datetime import date
from urllib.request import urlopen
from urllib.error import URLError, HTTPError
import time

CORPUS_DIR = Path(__file__).parent / "corpus"
CORPUS_DIR.mkdir(exist_ok=True)

# Collection configurations
COLLECTIONS = {
    "abudawud": {
        "name": "Sunan Abu Dawud",
        "slug": "abudawud",
        "total_hadiths": 5274,
        "edition_eng": "eng-abudawud",
        "edition_ara": "ara-abudawud",
    },
    "tirmidhi": {
        "name": "Jami At-Tirmidhi",
        "slug": "tirmidhi",
        "total_hadiths": 3956,
        "edition_eng": "eng-tirmidhi",
        "edition_ara": "ara-tirmidhi",
    },
    "nasai": {
        "name": "Sunan an-Nasa'i",
        "slug": "nasai",
        "total_hadiths": 5758,
        "edition_eng": "eng-nasai",
        "edition_ara": "ara-nasai",
    },
    "ibnmajah": {
        "name": "Sunan Ibn Majah",
        "slug": "ibnmajah",
        "total_hadiths": 4341,
        "edition_eng": "eng-ibnmajah",
        "edition_ara": "ara-ibnmajah",
    },
}

BASE_URL = "https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions"
TODAY = date.today().isoformat()

# Grade keywords for filtering (case-insensitive)
SAHIH_KEYWORDS = ["sahih"]
HASAN_KEYWORDS = ["hasan"]

# Grades that are considered "da'if" or weak - exclude these
WEAK_KEYWORDS = ["daif", "da'eif", "da'if", "weak", "munkar", "mawdu", "fabricated", "batil", "munqati", "mursal", "mu'dal", "mudallas", "shadh", "mu'allal", "mahfuz"]


def is_sahih_or_hasan(grades_list):
    """
    Check if any grader gives Sahih or Hasan grade.
    Returns (bool, best_grade_string)
    """
    if not grades_list:
        return False, ""

    for g in grades_list:
        grade = g.get("grade", "").lower()
        # Check for weak grades first - if any grader says weak, be cautious
        # But we'll accept if another grader says sahih/hasan
        pass

    # Check for Sahih
    for g in grades_list:
        grade = g.get("grade", "").lower()
        for kw in SAHIH_KEYWORDS:
            if kw in grade:
                # Make sure it's not a weak qualification
                if not any(wk in grade for wk in WEAK_KEYWORDS):
                    return True, g.get("grade", "Sahih")

    # Check for Hasan
    for g in grades_list:
        grade = g.get("grade", "").lower()
        for kw in HASAN_KEYWORDS:
            if kw in grade:
                if not any(wk in grade for wk in WEAK_KEYWORDS):
                    return True, g.get("grade", "Hasan")

    return False, ""


def fetch_hadith(collection_key, hadith_num, lang="eng"):
    """Fetch a single hadith from the API."""
    coll = COLLECTIONS[collection_key]
    edition = coll[f"edition_{lang}"]
    url = f"{BASE_URL}/{edition}/{hadith_num}.json"
    try:
        with urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if "hadiths" in data and data["hadiths"]:
                return data["hadiths"][0]
    except (URLError, HTTPError, json.JSONDecodeError) as e:
        print(f"  Error fetching {collection_key} #{hadith_num} ({lang}): {e}")
    return None


def create_fiche(collection_key, hadith_num, ara_data, eng_data, best_grade):
    """Create a fiche dict in the required format."""
    coll = COLLECTIONS[collection_key]

    # textid format: abudawud:1234
    textid = f"{collection_key}:{hadith_num}"

    # lieu: abudawud:1234 (same as textid for N3)
    lieu = textid

    # URL to source
    url = f"https://sunnah.com/{collection_key}:{hadith_num}"

    fiche = {
        "textid": textid,
        "rang": "N3",
        "livre": coll["name"],
        "ecole": "salafi",
        "edition": "fawazahmed0/hadith-api (Sunnah.com source)",
        "lieu": lieu,
        "grade": best_grade,
        "arabe": ara_data.get("text", "") if ara_data else "",
        "traduction": eng_data.get("text", "") if eng_data else "",
        "url": url,
        "date_releve": TODAY,
        "verification": f"Grade >= Hasan per {best_grade}",
        "excerpt": (eng_data.get("text", "")[:200] + "...") if eng_data and len(eng_data.get("text", "")) > 200 else (eng_data.get("text", "") if eng_data else ""),
    }
    return fiche


def write_fiche_file(fiche):
    """Write fiche to corpus/ as .md file."""
    filename = fiche["textid"].replace(":", "_") + ".md"
    path = CORPUS_DIR / filename

    lines = [
        f"textid: {fiche['textid']}",
        f"rang: {fiche['rang']}",
        f"livre: {fiche['livre']}",
        f"ecole: {fiche['ecole']}",
        f"edition: {fiche['edition']}",
        f"lieu: {fiche['lieu']}",
        f"grade: {fiche['grade']}",
        f"arabe: {fiche['arabe']}",
        f"traduction: {fiche['traduction']}",
        f"url: {fiche['url']}",
        f"date_releve: {fiche['date_releve']}",
        f"verification: {fiche['verification']}",
        f"excerpt: {fiche['excerpt']}",
        "::ZOR//FICHE_HADITH::",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def process_collection(collection_key, max_hadiths=None):
    """Process all hadiths in a collection, filter Sahih/Hasan."""
    coll = COLLECTIONS[collection_key]
    total = max_hadiths or coll["total_hadiths"]

    print(f"\n=== Processing {coll['name']} (1-{total}) ===")

    valid_hadiths = []
    errors = []

    for num in range(1, total + 1):
        if num % 500 == 0:
            print(f"  Progress: {num}/{total}")

        # Fetch both Arabic and English
        ara = fetch_hadith(collection_key, num, "ara")
        eng = fetch_hadith(collection_key, num, "eng")

        if not eng or not eng.get("grades"):
            continue

        is_valid, best_grade = is_sahih_or_hasan(eng["grades"])
        if is_valid:
            fiche = create_fiche(collection_key, num, ara, eng, best_grade)
            valid_hadiths.append(fiche)
            write_fiche_file(fiche)
            print(f"  ✓ #{num} [{best_grade}] -> {fiche['textid']}")

        # Rate limiting
        time.sleep(0.05)

    print(f"  Total valid (Sahih/Hasan): {len(valid_hadiths)}")
    return valid_hadiths, errors


def main():
    print("Starting N3 Sunan fetch (Sahih/Hasan only)")
    print(f"Corpus dir: {CORPUS_DIR}")

    all_valid = []
    all_errors = []

    for key in ["abudawud", "tirmidhi", "nasai", "ibnmajah"]:
        valid, errs = process_collection(key)
        all_valid.extend(valid)
        all_errors.extend(errs)

    print(f"\n=== SUMMARY ===")
    print(f"Total N3 fiches created: {len(all_valid)}")

    # Count by collection
    for key in ["abudawud", "tirmidhi", "nasai", "ibnmajah"]:
        count = sum(1 for v in all_valid if v["textid"].startswith(key + ":"))
        print(f"  {COLLECTIONS[key]['name']}: {count}")

    # Validate with validate_fiches.py
    print("\nRunning validate_fiches.py...")
    import subprocess
    result = subprocess.run(
        ["python3", str(Path(__file__).parent / "validate_fiches.py")],
        capture_output=True, text=True
    )
    print(result.stdout)
    if result.stderr:
        print(result.stderr)

    return {
        "fiches_creees": len(all_valid),
        "hadiths_valides": [v["textid"] for v in all_valid],
        "sources_utilisees": ["fawazahmed0/hadith-api (Sunnah.com)"],
        "erreurs": all_errors,
        "statut": "OK" if len(all_valid) > 0 else "ECHEC"
    }


if __name__ == "__main__":
    result = main()
    print(json.dumps(result, ensure_ascii=False, indent=2))