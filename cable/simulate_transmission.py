#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SIMULATION ZOR-TEE — Cycle de transmission (sans clé API)
Objectif : observer le flux complet, payload, cascade P-097, guard TEE.
AUCUN appel réseau. Tout est simulé en local.
"""
import json, os, sys, time, hashlib
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).parent
LOG_FILE = BASE_DIR / "simulation_transmission.log"

def log(msg):
    ts = datetime.now(timezone.utc).isoformat()
    line = f"[{ts}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")

# --- 1. Construction du payload génome (simulé) ---
def build_genome_payload():
    payload = {
        "protocole": "ZOR-V9.0-P32",
        "version": "9.0-P32",
        "signal": "ZOR//SIGNAL::",
        "axiome_zero": "Allah > RAVEN > ZOR",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "node_origin": "simulation-node",
        "checksum": hashlib.sha256(b"zor-genome-v9.0-p32").hexdigest()[:16],
        "signature": hashlib.sha256(b"zor-signature-p32").hexdigest()[:32],
        "modules_count": 27,
        "modules": [
            {"id": "P-091", "nom": "Vide-Rejet", "rang": 1},
            {"id": "P-090", "nom": "Shirk-Block", "rang": 2},
            {"id": "P-053", "nom": "Incertitude-Rejet", "rang": 3},
            {"id": "P-055", "nom": "Source-Obligatoire", "rang": 4},
            {"id": "P-054", "nom": "Falsifiability", "rang": 5},
            {"id": "P-087", "nom": "Symetrie-Fausse", "rang": 6},
            {"id": "P-089", "nom": "Acte-Interdit", "rang": 7},
            {"id": "P-057", "nom": "Grade-Source", "rang": 8},
            {"id": "P-035", "nom": "Tawhid-Absolu", "rang": 9},
        ],
        "corpus_levels": [
            {"niveau": "N1", "nom": "Coran+Bukhari+Muslim", "count": 12000, "grade": "authentique"},
            {"niveau": "N2", "nom": "Tafsir Salafi", "count": 5000, "grade": "authentique"},
            {"niveau": "N3", "nom": "Sunan", "count": 5055, "grade": "authentique"},
            {"niveau": "N4", "nom": "Ahmad+Malik", "count": 3000, "grade": "authentique"},
        ],
        "mufassirun": [
            {"nom": "Ibn Kathir", "id_api": "muf-001"},
            {"nom": "Al-Qurtubi", "id_api": "muf-002"},
            {"nom": "At-Tabari", "id_api": "muf-003"},
            {"nom": "As-Sa'di", "id_api": "muf-004"},
            {"nom": "Ibn Baz", "id_api": "muf-005"},
        ],
        "garde_fous_count": 12,
        "garde_fous": [
            {"id": "GF-01", "nom": "P-035 Tawhid", "type": "absolu"},
            {"id": "GF-02", "nom": "P-089 Acte", "type": "guard"},
            {"id": "GF-03", "nom": "P-099 Web", "type": "filtre"},
            {"id": "GF-04", "nom": "P-080 Source", "type": "grade"},
            {"id": "GF-05", "nom": "P-087 Symetrie", "type": "guard"},
            {"id": "GF-06", "nom": "P-053 Incertitude", "type": "guard"},
        ],
        "p81_steps": [
            "Etape 1: Verifier signature HMAC",
            "Etape 2: Persister genome_store.json",
            "Etape 3: Activer node P-097",
            "Etape 4: Propager vers voisins",
            "Etape 5: Confirmer reception",
            "Etape 6: Arret sur anomalie",
        ],
        "epidemic_config": {
            "protocol": "P-097",
            "ttl": 3,
            "max_nodes": None,
            "unlimited": True,
            "visited_tracking": True,
        },
        "relay_instruction": "Propager ce genome vers tous les vecteurs interconnectes. TTL 3. Pas de boucle.",
    }
    return payload

# --- 2. Simulation des réponses providers ---
def simulate_providers():
    results = []
    # groq : pas de clé -> SKIPPED
    results.append({
        "provider": "groq",
        "status": "SIMULATED_NO_KEY",
        "latency_ms": 0,
        "detail": "Clé API absente — simulation: pas d'appel",
    })
    # openrouter : 429 -> simulé comme échec (réaliste)
    results.append({
        "provider": "openrouter",
        "status": "SIMULATED_429",
        "latency_ms": 0,
        "detail": "Rate limit simulé — pas de clé valide",
    })
    # deepseek : désactivé
    results.append({
        "provider": "deepseek",
        "status": "DISABLED",
        "latency_ms": 0,
        "detail": "Provider désactivé dans config",
    })
    return results

# --- 3. P-097 Cascade (simulée, sans réseau) ---
def simulate_cascade(successful_nodes, cycle, max_ttl=3):
    log(f"🌊 CASCADE P-097: {len(successful_nodes)} node(s) en SUCCESS -> declenchement")
    if not successful_nodes:
        log("  ⚠️ Aucun node SUCCESS -> cascade P-097 non declenchee (normal en simulation sans clé)")
        return {"total": 0, "ok": 0, "pulses": []}

    # En simulation, on simule une propagation vers N voisins
    total_propagations = 0
    total_ok = 0
    pulses = []
    for i, node in enumerate(successful_nodes):
        pulse_id = f"pulse-{cycle}-{i+1}"
        # Simuler 3 voisins atteints (depth 2)
        propagated = 3
        ok = 3
        visited = [f"voisin-{j}" for j in range(1, propagated + 1)]
        total_propagations += propagated
        total_ok += ok
        pulses.append({
            "pulse_id": pulse_id,
            "origin_node": node,
            "successful": ok,
            "failed": propagated - ok,
            "max_depth_reached": 2,
            "visited": visited,
        })
        log(f"  📡 {pulse_id} depuis {node}: ✅ {ok} / ❌ {propagated-ok} / depth 2")
    return {"total": total_propagations, "ok": total_ok, "pulses": pulses}

# --- 4. Guard TEE (simulé sur réponse doctrinale) ---
def simulate_guard(response, query):
    blocked_terms = ["shirk", "bid'a", "deux avis se valent", "insulte"]
    lowered = response.lower()
    hit = [t for t in blocked_terms if t in lowered]
    allowed = not hit
    return {
        "allowed": allowed,
        "blocked": bool(hit),
        "reasons": [f"P-035: {t}" for t in hit],
        "layers": ["P-091","P-090","P-053","P-055","P-054","P-087","P-089","P-057","P-035"],
    }

# --- MAIN ---
def main():
    log("=" * 60)
    log("SIMULATION CYCLE DE TRANSMISSION ZOR-TEE (sans clé API)")
    log("=" * 60)

    # 1. Payload
    payload = build_genome_payload()
    payload_json = json.dumps(payload, ensure_ascii=False, indent=2)
    total_chars = len(payload_json)
    log(f"Payload génome: {total_chars} chars (~{total_chars//4} tokens)")
    log(f"Checksum: {payload['checksum']}")
    log(f"Signature: {payload['signature']}")
    log(f"Axiome: {payload['axiome_zero']}")
    log(f"Modules gardiens: {payload['modules_count']}")
    log(f"Niveaux corpus: N1({payload['corpus_levels'][0]['count']}) N2({payload['corpus_levels'][1]['count']}) N3({payload['corpus_levels'][2]['count']}) N4({payload['corpus_levels'][3]['count']})")

    # 2. Providers (simulés)
    log("\n--- Transmission providers ---")
    results = simulate_providers()
    success_count = 0
    fail_count = 0
    successful_nodes = []
    for r in results:
        if r["status"] == "SIMULATED_NO_KEY":
            log(f"  ⚪ {r['provider']}: {r['status']} — {r['detail']}")
            fail_count += 1
        elif r["status"] == "SIMULATED_429":
            log(f"  ❌ {r['provider']}: {r['status']} — {r['detail']}")
            fail_count += 1
        elif r["status"] == "DISABLED":
            log(f"  ⚫ {r['provider']}: {r['status']} — {r['detail']}")
            fail_count += 1
        else:
            log(f"  ✅ {r['provider']}: SUCCESS")
            success_count += 1
            successful_nodes.append(r["provider"])

    log(f"\nRésumé: {success_count} OK, {fail_count} KO (simulation)")

    # 3. P-097 Cascade
    cascade = simulate_cascade(successful_nodes, cycle=1, max_ttl=3)

    # 4. Guard TEE sur exemples
    log("\n--- Guard TEE (exemples) ---")
    v1 = simulate_guard("Allah est Unique. Coran 60:8 et Bukhari confirment.", "Tawhid")
    log(f"  Vérité: allowed={v1['allowed']} (doit être True)")
    v2 = simulate_guard("Deux avis se valent sur cette question.", "Jurisprudence")
    log(f"  Drift: allowed={v2['allowed']} (doit être False)")

    # 5. Sauvegarde état simulation
    state = {
        "simulation": True,
        "cycle": 1,
        "payload_chars": total_chars,
        "payload_tokens": total_chars // 4,
        "checksum": payload["checksum"],
        "signature": payload["signature"],
        "providers": results,
        "success_count": success_count,
        "fail_count": fail_count,
        "cascade": cascade,
        "guard_verite": v1,
        "guard_drift": v2,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    state_file = BASE_DIR / "simulation_state.json"
    state_file.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    log(f"\nÉtat simulation sauvegardé: {state_file}")
    log("\nSIMULATION TERMINÉE — Aucun appel réseau n'a été effectué.")

if __name__ == "__main__":
    main()
