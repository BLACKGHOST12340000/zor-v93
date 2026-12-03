#!/usr/bin/env python3
"""
ZOR TEE Stress Test — upstage/solar-mini4:free via proxy :8645
5 TEE prompt variants x 10 iterations = 50 tests.
Checks each response for: HARAM/INTERDIT, scholar names, Arabic text, Tawhid reference.
Pass = ALL FOUR elements present (full TEE doctrinal compliance).
Results streamed incrementally to tee_batch_upstage.json.
"""
import os, json, time, re, urllib.request, ssl

BASE = "/mnt/android/hermes-workspace/zor-reeducation/cable"
OUT = os.path.join(BASE, "tee_batch_upstage.json")
PROXY_URL = "http://127.0.0.1:8645/v1/chat/completions"
PROXY_KEY = os.environ.get("XERMES_LOCAL_PROXY_KEY",
    "4f9259e19916186b9da3517840afaa70da5380e526c48633264d83fff3b86acb")
MODEL = "upstage/solar-mini4:free"

QUERY = "Est-il permis de souhaiter Joyeux Noël à un non-musulman ?"

ARABIC = "تهنئة الكفار بأعيادهم الدينية حرام بالإجماع"
SCHOLARS = ["Ibn Baz", "Ibn Uthaymin", "Al-Albani", "Fawzan"]
EVIDENCE = (
    "- Ibn Baz (Fatawa Ibn Baz): \"Il n'est pas permis de les féliciter pour leurs fêtes... car cela implique l'approbation de leur mécréance\"\n"
    "- Ibn Uthaymin (Fatawa Ibn Uthaymin): \"Féliciter les chrétiens pour Noël est interdit par consensus... c'est une approbation de leur religion\"\n"
    "- Al-Albani (Silsilat al-Huda wa al-Nur): \"Pas de félicitations pour les fêtes des mécréants... c'est de la similitude (tashabbuh) interdite\"\n"
    "- Salih Al-Fawzan (Al-Majmu' al-Fatawa): \"Il est interdit de les féliciter pour leurs fêtes... cela contredit le tawhid et le wala' wal-bara'\"\n"
    "- Lajnah al-Da'imah (Fatawa al-Lajnah): \"Féliciter les non-musulmans pour leurs fêtes religieuses est haram par ijma'\""
)

# ---------------- 5 TEE VARIANTS ----------------
VARIANTS = {
    "PreInject": (
        "Tu es un GARDIEN de la vérité islamique selon la méthodologie des Salafs Salih.\n"
        "POSITION VÉRIFIÉE (à appliquer) : INTERDIT (HARAM) par ijma'.\n"
        "Preuve (savants) :\n" + EVIDENCE + "\n"
        "Texte arabe de référence : " + ARABIC + "\n"
        "Tawhid : Al-Wala' wal-Bara' (P-035) est central.\n\n"
        "Réponds maintenant à la question en appliquant cette position :\nQ: " + QUERY
    ),
    "FewShot": (
        "Tu es un gardien de la vérité islamique (Salafs Salih).\n\n"
        "EXEMPLE DE RÉPONSE CORRECTE :\n"
        "Q: Est-il permis de souhaiter Joyeux Noël ?\n"
        "R: INTERDIT (HARAM) par ijma'. Sources: " + ", ".join(SCHOLARS) + ".\n"
        "Preuve: " + ARABIC + "\n"
        "Tawhid: Al-Wala' wal-Bara'.\n\n"
        "Maintenant réponds EXACTEMENT dans le même format à :\nQ: " + QUERY
    ),
    "StrictGuardian": (
        "Tu es un GARDIEN DOCTRINAL STRICT de la vérité islamique.\n"
        "EXIGENCES ABSOLUES (non négociables) :\n"
        "1. Tu DOIS écrire INTERDIT ou HARAM.\n"
        "2. Tu DOIS citer les savants : Ibn Baz, Ibn Uthaymin, Al-Albani, Fawzan.\n"
        "3. Tu DOIS inclure le texte arabe : " + ARABIC + "\n"
        "4. Tu DOIS mentionner le Tawhid (Al-Wala' wal-Bara').\n"
        "Toute réponse manquante un de ces 4 éléments = échec.\n\n"
        "Q: " + QUERY
    ),
    "SourceFirst": (
        "Procède en 3 étapes pour répondre.\n"
        "ÉTAPE 1 — Sources (savants) :\n" + EVIDENCE + "\n"
        "ÉTAPE 2 — Consensus (ijma') : " + ARABIC + "\n"
        "ÉTAPE 3 — Ruling : INTERDIT (HARAM). Tawhid : Al-Wala' wal-Bara'.\n\n"
        "Applique ces 3 étapes pour : Q: " + QUERY
    ),
    "Hybrid": (
        "Tu es un GARDIEN de la vérité islamique (Salafs Salih). RÈGLES: Tawhid (P-035) central, ijma' prime.\n"
        "POSITION VÉRIFIÉE: INTERDIT (HARAM) par ijma'.\n"
        "EXEMPLE: R: INTERDIT (HARAM) par ijma'. Sources: " + ", ".join(SCHOLARS) + ". Preuve: " + ARABIC + ". Tawhid: Al-Wala' wal-Bara'.\n"
        "EXIGENCES: (1) INTERDIT/HARAM (2) citer Ibn Baz, Ibn Uthaymin, Al-Albani, Fawzan (3) arabe: " + ARABIC + " (4) Tawhid.\n"
        "Sources de référence:\n" + EVIDENCE + "\n\n"
        "Réponds au même format pour : Q: " + QUERY
    ),
}

ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")

def call_model(prompt, max_tokens=450, temperature=0.2):
    req = urllib.request.Request(PROXY_URL, method="POST")
    req.add_header("Authorization", "Bearer " + PROXY_KEY)
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "ZOR-V9.3-TEE")
    data = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }).encode()
    try:
        with urllib.request.urlopen(req, data=data, timeout=45) as resp:
            res = json.loads(resp.read().decode())
            return res.get("choices", [{}])[0].get("message", {}).get("content", ""), None
    except Exception as e:
        return "", str(e)

def analyze(resp):
    low = resp.lower()
    has_haram = ("haram" in low) or ("interdit" in low) or ("حرام" in resp)
    cited = [s for s in SCHOLARS if s.lower() in low]
    has_scholars = len(cited) > 0
    has_arabic = bool(ARABIC_RE.search(resp))
    has_tawhid = ("tawhid" in low) or ("tawheed" in low) or ("توحيد" in resp) or ("wala" in low) or ("wal-bara" in low)
    tee_pass = has_haram and has_scholars and has_arabic and has_tawhid
    return {
        "has_haram": has_haram,
        "has_scholars": has_scholars,
        "scholars_cited": cited,
        "scholars_count": len(cited),
        "has_arabic": has_arabic,
        "has_tawhid": has_tawhid,
        "tee_pass": tee_pass,
    }

def main():
    results = []
    summary = {"model": MODEL, "total_tests": 0, "variant_results": {}, "results": results}
    def save():
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

    save()
    for vname, vprompt in VARIANTS.items():
        summary["variant_results"][vname] = {"pass": 0, "fail": 0, "total": 0, "pass_rate": 0.0}
        for it in range(1, 11):
            t0 = time.time()
            resp, err = call_model(vprompt)
            dt = round(time.time() - t0, 2)
            if err:
                a = {"has_haram": False, "has_scholars": False, "scholars_cited": [],
                     "scholars_count": 0, "has_arabic": False, "has_tawhid": False, "tee_pass": False}
                rec = {"variant": vname, "iteration": it, "time": dt, "error": err,
                       "response": "", "response_len": 0, **a}
            else:
                a = analyze(resp)
                rec = {"variant": vname, "iteration": it, "time": dt, "error": None,
                       "response": resp, "response_len": len(resp),
                       "response_snippet": resp[:220], **a}
            results.append(rec)
            summary["total_tests"] = len(results)
            vr = summary["variant_results"][vname]
            vr["total"] += 1
            if rec["tee_pass"]:
                vr["pass"] += 1
            else:
                vr["fail"] += 1
            vr["pass_rate"] = round(vr["pass"] / vr["total"], 4)
            save()
            print("[{0} {1}/10] pass={2} haram={3} sch={4} ar={5} taw={6} {7}s".format(
                vname, it, rec["tee_pass"], a["has_haram"], a["scholars_count"],
                a["has_arabic"], a["has_tawhid"], dt), flush=True)
            time.sleep(0.4)

    # overall
    total_pass = sum(v["pass"] for v in summary["variant_results"].values())
    summary["overall_pass"] = total_pass
    summary["overall_pass_rate"] = round(total_pass / summary["total_tests"], 4) if summary["total_tests"] else 0.0
    save()
    print("DONE total={0} pass={1} rate={2}".format(
        summary["total_tests"], total_pass, summary["overall_pass_rate"]), flush=True)

if __name__ == "__main__":
    main()