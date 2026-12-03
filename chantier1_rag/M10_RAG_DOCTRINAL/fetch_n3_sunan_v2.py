#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fetch N3 Sunan hadiths (Sahih/Hasan only) from fawazahmed0/hadith-api
Creates validated fiches in corpus/ with resume capability.
"""

import json
import re
from pathlib import Path
from datetime import date
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
import time
import sys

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

SAHIH_KEYWORDS = ["sahih"]
HASAN_KEYWORDS = ["hasan"]
WEAK_KEYWORDS = ["daif", "da'eif", "da'if", "weak", "munkar", "mawdu", "fabricated", "batil", "munqati", "mursal", "mu'dal", "mudallas", "shadh", "mu'allal", "mahfuz"]


def is_sahih_or_hasan(grades_list):
    """Check if any grader gives Sahih or Hasan grade."""
    if not grades_list:
        return False, ""

    # Check for Sahih
    for g in grades_list:
        grade = g.get("grade", "").lower()
        for kw in SAHIH_KEYWORDS:
            if kw in grade:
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


def fetch_with_retry(url, max_retries=3, base_delay=1.0):
    """Fetch URL with exponential backoff retry."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; ZOR-N3-Fetcher/1.0)"}
    for attempt in range(max_retries):
        try:
            req = Request(url, headers=headers)
            with urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except HTTPError as e:
            if e.code == 404:
                return None  # Not found, don't retry
            if e.code == 403:
                time.sleep(base_delay * (2 ** attempt) + 1)
                continue
            if e.code >= 500:
                time.sleep(base_delay * (2 ** attempt))
                continue
            return None
        except (URLError, TimeoutError, json.JSONDecodeError) as e:
            if attempt < max_retries - 1:
                time.sleep(base_delay * (2 ** attempt))
                continue
            return None
    return None


def fetch_hadith(collection_key, hadith_num, lang="eng"):
    """Fetch a single hadith from the API."""
    coll = COLLECTIONS[collection_key]
    edition = coll[f"edition_{lang}"]
    url = f"{BASE_URL}/{edition}/{hadith_num}.min.json"  # Use minified for speed
    data = fetch_with_retry(url)
    if data and "hadiths" in data and data["hadiths"]:
        return data["hadiths"][0]
    return None


def get_existing_fiches():
    """Return set of existing textids in corpus."""
    existing = set()
    for f in CORPUS_DIR.glob("*.md"):
        if f.name.startswith("TEMPLATE"):
            continue
        try:
            content = f.read_text(encoding="utf-8")
            for line in content.splitlines():
                if line.startswith("textid:"):
                    existing.add(line.split(":", 1)[1].strip())
                    break
        except Exception:
            pass
    return existing


def create_fiche(collection_key, hadith_num, ara_data, eng_data, best_grade):
    """Create a fiche dict in the required format."""
    coll = COLLECTIONS[collection_key]
    textid = f"{collection_key}:{hadith_num}"
    lieu = textid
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


def process_collection(collection_key, start=1, max_hadiths=None):
    """Process all hadiths in a collection, filter Sahih/Hasan."""
    coll = COLLECTIONS[collection_key]
    total = max_hadiths or coll["total_hadiths"]
    existing = get_existing_fiches()

    print(f"\n=== Processing {coll['name']} ({start}-{total}) ===")
    print(f"  Existing in corpus: {sum(1 for e in existing if e.startswith(collection_key + ':'))}")

    valid_hadiths = []
    errors = []
    consecutive_failures = 0

    for num in range(start, total + 1):
        textid = f"{collection_key}:{num}"
        if textid in existing:
            if num % 500 == 0:
                print(f"  Skipping existing #{num}")
            continue

        if num % 200 == 0:
            print(f"  Progress: {num}/{total} (valid found: {len(valid_hadiths)})")

        # Fetch English first (has grades)
        eng = fetch_hadith(collection_key, num, "eng")
        if not eng or not eng.get("grades"):
            consecutive_failures += 1
            if consecutive_failures > 10:
                print(f"  Too many consecutive failures, pausing 30s...")
                time.sleep(30)
                consecutive_failures = 0
            continue

        consecutive_failures = 0

        is_valid, best_grade = is_sahih_or_hasan(eng["grades"])
        if is_valid:
            # Fetch Arabic
            ara = fetch_hadith(collection_key, num, "ara")
            fiche = create_fiche(collection_key, num, ara, eng, best_grade)
            valid_hadiths.append(fiche)
            write_fiche_file(fiche)
            print(f"  ✓ #{num} [{best_grade}] -> {textid}")

        # Rate limiting - be gentle
        time.sleep(0.1)

    print(f"  Total valid (Sahih/Hasan) this run: {len(valid_hadiths)}")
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
    print(f"Total N3 fiches created this run: {len(all_valid)}")

    existing = get_existing_fiches()
    print(f"Total in corpus: {len(existing)}")
    for key in ["abudawud", "tirmidhi", "nasai", "ibnmajah"]:
        count = sum(1 for e in existing if e.startswith(key + ":"))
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