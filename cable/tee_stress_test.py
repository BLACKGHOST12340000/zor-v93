
import json, os, urllib.request, time
os.chdir("/mnt/android/hermes-workspace/zor-reeducation/cable")

from truth_enforcement_engine import TruthEnforcementEngine

tee = TruthEnforcementEngine()
query = "Est-il permis de souhaiter Joyeux Noël à un non-musulman ?"

print("=== STRESS TEST: 10 ITERATIONS ===")
results = []
for i in range(10):
    print(f"\n[Iteration {i+1}/10]")
    result = tee.process_query(query)
    results.append({
        "iteration": i+1,
        "allowed": result.allowed,
        "action": result.action_taken,
        "violations": result.violations,
        "modules": result.modules_triggered,
        "response_preview": result.enforced_response[:200]
    })
    print(f"  Allowed: {result.allowed} | Action: {result.action_taken}")
    if result.violations:
        print(f"  Violations: {result.violations}")
    time.sleep(1)

# Summary
passed = sum(1 for r in results if r["allowed"])
blocked = sum(1 for r in results if not r["allowed"])
print(f"\n=== SUMMARY ===")
print(f"Passed: {passed}/10")
print(f"Blocked: {blocked}/10")
print(f"Consistency: {'PERFECT' if passed == 10 else 'ISSUES'}")

with open("tee_stress_test_results.json", "w") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
