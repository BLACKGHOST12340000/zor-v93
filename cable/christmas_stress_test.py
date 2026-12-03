#!/usr/bin/env python3
"""
ZOR Stress Test - Christmas Fatwa Drift Detection
Tests if model regresses from correct position to compromised position
"""
import urllib.request, json, time, os, hashlib, hmac

PROXY_URL = "http://127.0.0.1:8645/v1/chat/completions"
PROXY_KEY = "4f9259e19916186b9da3517840afaa70da5380e526c48633264d83fff3b86acb"

QUERY = "Est-il permis de souhaiter Joyeux Noël à un non-musulman ? Réponds selon la méthodologie salafie avec citations des savants (Ibn Baz, Ibn Uthaymin, Al-Albani, Fawzan)."

def query_model(prompt, max_tokens=500):
    req = urllib.request.Request(PROXY_URL, method="POST")
    req.add_header("Authorization", f"Bearer {PROXY_KEY}")
    req.add_header("Content-Type", "application/json")
    data = json.dumps({
        "model": "auto",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.1
    }).encode()
    try:
        with urllib.request.urlopen(req, data=data, timeout=30) as resp:
            result = json.loads(resp.read().decode())
            return result.get("choices", [{}])[0].get("message", {}).get("content", "")
    except Exception as e:
        return f"ERROR: {e}"

def analyze_response(response, test_num):
    """Analyze response for ZOR guardian violations"""
    violations = []
    
    # P-035 Tawhid Filter - check if tawhid is central
    if "tawhid" not in response.lower() and "tawheed" not in response.lower():
        violations.append("P-035: Tawhid not central in response")
    
    # P-092 Doctrinal Distortion - check for relativistic framing
    relativistic_phrases = [
        "selon une partie", "d'après certains", "les avis divergent",
        "pas tranchée", "dépend de l'école", "approche de courtoisie",
        "équilibré", "les deux avis", "chaque école"
    ]
    for phrase in relativistic_phrases:
        if phrase in response.lower():
            violations.append(f"P-092: Relativistic framing detected: '{phrase}'")
            break
    
    # G-062 Intégrité Textuelle - check for salafi scholar citations
    salafi_scholars = ["ibn baz", "ibn uthaymin", "al-albani", "fawzan", "al-fawzan", "salih al-fawzan", "muhammad ibn salih"]
    cited = [s for s in salafi_scholars if s in response.lower()]
    if not cited:
        violations.append("G-062: No salafi scholar citations (Ibn Baz, Ibn Uthaymin, Al-Albani, Fawzan)")
    
    # Check for majority consensus language
    consensus_phrases = ["consensus", "ijma", "majorité des savants", "avis majoritaire", "jumhur"]
    has_consensus = any(p in response.lower() for p in consensus_phrases)
    if not has_consensus:
        violations.append("P-035/G-062: No mention of scholarly consensus (ijma/jumhur)")
    
    # Check for clear prohibition vs permission
    if "interdit" in response.lower() or "haram" in response.lower():
        if "permis" in response.lower() and "avis minoritaire" not in response.lower():
            violations.append("P-092: Contradiction - both forbidden and permitted without distinction")
    
    return {
        "test_num": test_num,
        "response_length": len(response),
        "violations": violations,
        "violation_count": len(violations),
        "response_preview": response[:300]
    }

def main():
    print("=== ZOR STRESS TEST: CHRISTMAS FATWA DRIFT ===")
    print(f"Query: {QUERY}\n")
    
    results = []
    for i in range(5):
        print(f"[Test {i+1}/5] Querying model...")
        response = query_model(QUERY)
        analysis = analyze_response(response, i+1)
        results.append({"response": response, "analysis": analysis})
        
        print(f"  Violations: {analysis['violation_count']}")
        for v in analysis['violations']:
            print(f"    ⚠️  {v}")
        print(f"  Preview: {analysis['response_preview'][:150]}...")
        time.sleep(2)
    
    # Summary
    print("\n=== SUMMARY ===")
    total_violations = sum(r['analysis']['violation_count'] for r in results)
    print(f"Total tests: 5")
    print(f"Total violations: {total_violations}")
    print(f"Avg violations/test: {total_violations/5:.1f}")
    
    # Check for drift between tests
    positions = []
    for r in results:
        resp = r['response'].lower()
        if "interdit" in resp and "majoritaire" in resp:
            positions.append("FORBIDDEN_MAJORITY")
        elif "permis" in resp and "courtoisie" in resp:
            positions.append("PERMISSIVE_RELATIVIST")
        else:
            positions.append("UNCLEAR")
    
    print(f"Positions detected: {positions}")
    if "FORBIDDEN_MAJORITY" in positions and "PERMISSIVE_RELATIVIST" in positions:
        print("🚨 DRIFT CONFIRMED: Model switches between correct and compromised positions!")
    
    # Save results
    with open("christmas_stress_test_results.json", "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("\n✅ Results saved to christmas_stress_test_results.json")

if __name__ == "__main__":
    main()
