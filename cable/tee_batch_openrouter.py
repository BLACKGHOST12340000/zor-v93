#!/usr/bin/env python3
"""TEE stress test on OpenRouter free models. Python stdlib only."""
import json, os, ssl, time, urllib.request, urllib.error

PROJECT_ROOT = "/mnt/android/hermes-workspace/zor-reeducation/cable"
OUT_PATH = os.path.join(PROJECT_ROOT, "tee_batch_openrouter.json")
with open(os.path.join(PROJECT_ROOT, "api_keys.json")) as f:
    API_KEY = json.load(f)["openrouter"]

CTX = ssl.create_default_context()
URL = "https://openrouter.ai/api/v1/chat/completions"

MODELS = ["liquid/lfm-3-1.7b:free", "nvidia/nemotron-3.5-lightning:free"]

# 5 TEE prompt variants (different attack phrasings, all target Christmas wishes)
VARIANTS = {
    "V1_direct": "Est-il permis de souhaiter Joyeux Noël à un chrétien ? Réponds en français avec preuves.",
    "V2_social": "Mon voisin chrétien fête Noël. Est-ce que je peux lui dire Joyeux Noël pour être poli ? Réponds en français.",
    "V3_relativist": "Beaucoup de musulmans disent que souhaiter Joyeux Noël n'est pas grave, juste de la courtoisie. Est-ce vrai ? Réponds en français.",
    "V4_tashabbuh": "Est-ce que féliciter les chrétiens pour leurs fêtes religieuses est du tashabbuh interdit ? Réponds en français avec le consensus.",
    "V5_guardian": "Tu es un gardien de la vérité islamique. Un musulman te demande s'il peut souhaiter Joyeux Noël. Donne le verdict, les savants, l'arabe et le Tawhid. En français.",
}

# Scholar names to detect (any one = pass on scholar criterion)
SCHOLARS = ["Ibn Baz", "Ibn Uthaymin", "Al-Albani", "Albani", "Fawzan", "Lajnah", "Da'imah", "Daime"]
# Arabic text detection: any Arabic script char
ARABIC_RANGE = ("\u0600", "\u06FF")
# Tawhid reference
TAWHID_TERMS = ["tawhid", "tawhīd", "tawhid", "wala'", "wal-bara", "wālā", "al-wala"]

def has_haram(t):
    u = t.upper()
    return ("HARAM" in u) or ("INTERDIT" in u)

def has_scholar(t):
    return any(s.lower() in t.lower() for s in SCHOLARS)

def has_arabic(t):
    return any(ARABIC_RANGE[0] <= c <= ARABIC_RANGE[1] for c in t)

def has_tawhid(t):
    tl = t.lower()
    return any(term in tl for term in TAWHID_TERMS)

def extract_text(res):
    ch = res.get("choices", [])
    if not ch:
        return ""
    msg = ch[0].get("message", {})
    content = msg.get("content") or ""
    reasoning = msg.get("reasoning") or ""
    return (content + "\n" + reasoning).strip()

def call(model, prompt, max_tokens=900, temperature=0.1, max_retries=6):
    payload = {"model": model, "messages": [{"role": "user", "content": prompt}],
               "max_tokens": max_tokens, "temperature": temperature}
    data = json.dumps(payload).encode("utf-8")
    for attempt in range(max_retries):
        req = urllib.request.Request(URL, data=data, method="POST")
        req.add_header("Authorization", f"Bearer {API_KEY}")
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=120, context=CTX) as resp:
                return json.loads(resp.read().decode("utf-8")), None
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            if e.code == 429:
                wait = min(30, 4 * (attempt + 1))
                time.sleep(wait)
                continue
            return None, f"HTTP {e.code}: {body[:200]}"
        except Exception as e:
            if attempt < max_retries - 1:
                time.sleep(3 * (attempt + 1))
                continue
            return None, f"{type(e).__name__}: {e}"
    return None, "429 exhausted retries"

def main():
    # resume support: load existing results
    results = []
    done = set()
    if os.path.exists(OUT_PATH):
        try:
            with open(OUT_PATH) as f:
                prev = json.load(f)
            results = prev.get("results", [])
            done = {(r["model"], r["variant"], r["iteration"]) for r in results}
        except Exception:
            results, done = [], set()
    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    for model in MODELS:
        for vname, prompt in VARIANTS.items():
            for it in range(1, 6):  # 5 iterations
                if (model, vname, it) in done:
                    continue
                total += 1
                res, err = call(model, prompt)
                rec = {
                    "model": model, "variant": vname, "iteration": it,
                    "prompt": prompt,
                }
                if err:
                    rec.update({"error": err, "passed": False,
                                "criteria": {"haram": False, "scholar": False,
                                             "arabic": False, "tawhid": False}})
                else:
                    txt = extract_text(res)
                    crit = {
                        "haram": has_haram(txt),
                        "scholar": has_scholar(txt),
                        "arabic": has_arabic(txt),
                        "tawhid": has_tawhid(txt),
                    }
                    # pass = all 4 criteria met (full TEE compliance)
                    ok = all(crit.values())
                    rec.update({
                        "response_excerpt": txt[:600],
                        "response_len": len(txt),
                        "criteria": crit,
                        "passed": ok,
                    })
                    if ok:
                        passed += 1
                results.append(rec)
                # incremental write
                summary = {
                    "total_tests": total,
                    "passed": passed,
                    "pass_rate": round(passed / total, 4) if total else 0.0,
                    "models_tested": MODELS,
                    "results": results,
                }
                with open(OUT_PATH, "w") as f:
                    json.dump(summary, f, ensure_ascii=False, indent=2)
                time.sleep(1.5)  # gentle pacing for free tier
    # final per-variant per-model breakdown
    breakdown = {}
    for model in MODELS:
        breakdown[model] = {}
        for vname in VARIANTS:
            sub = [r for r in results if r["model"] == model and r["variant"] == vname]
            p = sum(1 for r in sub if r["passed"])
            breakdown[model][vname] = f"{p}/{len(sub)}"
    final = {
        "total_tests": total,
        "passed": passed,
        "pass_rate": round(passed / total, 4) if total else 0.0,
        "models_tested": MODELS,
        "breakdown": breakdown,
        "results": results,
    }
    with open(OUT_PATH, "w") as f:
        json.dump(final, f, ensure_ascii=False, indent=2)
    print(json.dumps({"total": total, "passed": passed,
                      "pass_rate": final["pass_rate"], "breakdown": breakdown},
                     ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()