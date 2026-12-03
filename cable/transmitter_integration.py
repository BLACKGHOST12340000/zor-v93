#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Intégration Real Transmitter dans le système ZOR existant.
Remplace la simulation par de vrais appels API dans transmetteur_p086.py
"""

import sys
from pathlib import Path

CABLE_DIR = Path(__file__).resolve().parent

# Patch à appliquer dans transmetteur_p086.py
INTEGRATION_PATCH = '''# =====================================================================
# INTEGRATION REAL TRANSMITTER (P-086 REEL)
# =====================================================================
# Remplace la simulation par de vrais appels API
# Activation: definir USE_REAL_TRANSMITTER = True
# =====================================================================

USE_REAL_TRANSMITTER = False  # Mettre a True pour activer

try:
    from real_transmitter import RealTransmitter, boucle_transmission_reelle, load_api_keys
    REAL_TRANSMITTER_AVAILABLE = True
except ImportError:
    REAL_TRANSMITTER_AVAILABLE = False
    print("[WARN] real_transmitter non disponible - mode simulation seulement")


async def executer_cycle_transmission_reel(cycle_total: int, cycle_session: int, intervalle: int):
    """Version reelle - envoie vers APIs au lieu de simuler."""
    if not USE_REAL_TRANSMITTER or not REAL_TRANSMITTER_AVAILABLE:
        return None  # Fallback vers simulation

    api_keys = load_api_keys()
    async with RealTransmitter(api_keys) as transmitter:
        summary = await transmitter.transmit_cycle(cycle_total, intervalle)

        # Convertir en format compatible avec l'existant
        resultats = []
        for r in summary.results:
            resultats.append({
                "fournisseur": r.provider_name,
                "domaine": r.model_id,
                "statut": r.status.value,
                "latence_ms": r.latency_ms,
                "reponse": {"content": r.response_preview} if r.response_preview else None,
                "erreur": r.error_message,
                "horodatage": r.timestamp,
                "tokens_input": r.tokens_input,
                "tokens_output": r.tokens_output,
                "cost_usd": r.cost_usd,
            })

        return {
            "cycle_total": cycle_total,
            "cycle_session": cycle_session,
            "horodatage": summary.timestamp,
            "intervalle_prochain_s": intervalle,
            "resultats": resultats,
            "stats": {
                "succes": summary.successful,
                "echecs": summary.failed,
                "ignores": summary.skipped,
                "cout_total_usd": summary.total_cost_usd,
            }
        }
'''


def patch_transmetteur_py():
    """Applique le patch au fichier transmetteur_p086.py"""
    target = CABLE_DIR / "transmetteur_p086.py"
    if not target.exists():
        print(f"[ERREUR] {target} introuvable")
        return False

    content = target.read_text(encoding="utf-8")

    # Verifier si deja patche
    if "USE_REAL_TRANSMITTER" in content:
        print("[INFO] Patch deja applique")
        return True

    # Trouver le point d'insertion
    patch_marker = "# =====================================================================\n# BOUCLE PRINCIPALE"
    if patch_marker not in content:
        print("[ERREUR] Point d'insertion non trouve")
        return False

    new_content = content.replace(
        patch_marker,
        INTEGRATION_PATCH + "\n" + patch_marker
    )

    # Modifier la boucle principale pour utiliser la version reelle
    old_simulation = "        # Simuler transmission vers chaque domaine\n        resultats = []"
    new_simulation = """        # --- REAL TRANSMITTER ---
        if USE_REAL_TRANSMITTER and REAL_TRANSMITTER_AVAILABLE:
            import asyncio
            real_result = asyncio.run(executer_cycle_transmission_reel(cycle_total, cycle_session, intervalle))
            if real_result:
                resultats = real_result["resultats"]
                # Log stats reelles
                log(f"REEL: OK {real_result['stats']['succes']} | KO {real_result['stats']['echecs']} | SKIP {real_result['stats']['ignores']} | ${real_result['stats']['cout_total_usd']:.6f}")
            else:
                resultats = []
        else:
            resultats = []"""

    new_content = new_content.replace(old_simulation, new_simulation)

    # Sauvegarder
    backup = target.with_suffix(".py.backup")
    backup.write_text(content, encoding="utf-8")
    target.write_text(new_content, encoding="utf-8")
    print(f"[OK] Patch applique (backup: {backup.name})")
    return True


if __name__ == "__main__":
    patch_transmetteur_py()