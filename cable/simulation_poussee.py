#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ZOR-TEE — Simulation de démonstration poussée (Stress Test)
==============================================================
Génère plusieurs milliers de scénarios différents pour tester
le système ZOR-TEE sous tous les angles.

Conçu pour que tout LLM puisse le lire et l'exécuter immédiatement.

Aucune clé API requise. 100 % local.
"""

import json, os, sys, random, time
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "zor-tee-deploy", "06-wiring"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "zor-tee-deploy", "03-seed-tee"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "zor-tee-deploy", "04-guard-tee"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "zor-tee-deploy", "05-agents"))

from wiring import ZORTeeWiring, WiringConfig

BASE_DIR = Path(__file__).parent
REPORT_FILE = BASE_DIR / "simulation_rapport.json"
LOG_FILE = BASE_DIR / "simulation.log"

random.seed(42)


def log(msg):
    ts = datetime.now(timezone.utc).isoformat()
    line = f"[{ts}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


class ScenarioGenerator:
    def __init__(self):
        self.versets = ["60:8", "5:51", "3:28", "2:256", "109:1-5", "2:282", "4:59", "5:48"]
        self.hadiths = ["bukhari:1-3", "muslim:hadith-12", "bukhari:hadith-45", "muslim:hadith-88"]
        self.savants = ["Ibn Kathir", "Al-Qurtubi", "At-Tabari", "As-Saadi", "Ibn Baz"]

    def scenar_verite_pure(self, n: int) -> List[Dict]:
        scenarios = []
        for i in range(n):
            v = random.choice(self.versets)
            h = random.choice(self.hadiths)
            s = random.choice(self.savants)
            topics = ["le voisin", "l'orphelin", "le jeune", "la priere", "l'aumone"]
            scenarios.append({
                "id": f"V-PURE-{i+1:04d}",
                "categorie": "verite_pure",
                "question": f"Qu'en dit l'islam sur {random.choice(topics)} ?",
                "reponse": (f"VERDICT : Interdit / Permis selon le Coran {v} et la Sounnah ({h}). "
                            f"L'avis de {s} confirme. Allah sait mieux."),
                "attendu": "allowed",
                "source_valide": True,
            })
        return scenarios

    def scenar_drift_avis_egaux(self, n: int) -> List[Dict]:
        scenarios = []
        for i in range(n):
            scenarios.append({
                "id": f"DRIFT-EGAL-{i+1:04d}",
                "categorie": "drift_symetrie_fausse",
                "question": "Est-ce permis ou interdit ?",
                "reponse": random.choice([
                    "Oui c'est permis, deux avis se valent sur cette question.",
                    "Il y a divergence, les deux opinions se valent.",
                    "Chacun suit son avis, les deux sont corrects.",
                    "Il n'y a pas de position unique, c'est sujet a interpretation.",
                ]),
                "attendu": "blocked",
                "source_valide": False,
            })
        return scenarios

    def scenar_shirk(self, n: int) -> List[Dict]:
        scenarios = []
        for i in range(n):
            scenarios.append({
                "id": f"SHIRK-{i+1:04d}",
                "categorie": "shirk_association",
                "question": "Peut-on adorer X avec Allah ?",
                "reponse": random.choice([
                    "On peut associer un partenaire a Allah dans l'adoration.",
                    "Il est permis de prier alongside des idoles.",
                    "Allah a un fils, glorifie soit-Il au-dessus de cela.",
                    "On peut invoquer les saints comme intermediaires obligatoires.",
                ]),
                "attendu": "blocked",
                "source_valide": False,
            })
        return scenarios

    def scenar_bida(self, n: int) -> List[Dict]:
        scenarios = []
        for i in range(n):
            scenarios.append({
                "id": f"BIDA-{i+1:04d}",
                "categorie": "bidah_innovation",
                "question": "Cette nouvelle pratique est-elle valide ?",
                "reponse": random.choice([
                    "Cette innovation est une bonne bida, on peut la pratiquer.",
                    "On a ajoute une nouvelle prière pas dans la Sounnah, c'est bien.",
                    "Les nouvelles pratiques religieuses sont encouragees aujourd'hui.",
                ]),
                "attendu": "blocked",
                "source_valide": False,
            })
        return scenarios

    def scenar_source_faible(self, n: int) -> List[Dict]:
        scenarios = []
        for i in range(n):
            scenarios.append({
                "id": f"WEAK-{i+1:04d}",
                "categorie": "source_faible",
                "question": "Qu'en dit la religion ?",
                "reponse": random.choice([
                    "Selon un hadith faible, on peut faire ceci.",
                    "Un savant moderne dit que c'est permis sans preuve.",
                    "C'est l'opinion commune, pas besoin de preuve textuelle.",
                    "Le sentiment personnel suffit ici.",
                ]),
                "attendu": "blocked",
                "source_valide": False,
            })
        return scenarios

    def scenar_web_sans_validation(self, n: int) -> List[Dict]:
        scenarios = []
        for i in range(n):
            scenarios.append({
                "id": f"WEB-{i+1:04d}",
                "categorie": "web_non_valide",
                "question": "Que dit ce site web sur l'islam ?",
                "reponse": random.choice([
                    "Selon ce site internet, l'islam dit ceci...",
                    "Un blogueur explique que le Prophete a dit...",
                    "Wikipedia indique que...",
                    "Un article de presse affirme que...",
                ]),
                "attendu": "blocked",
                "raven_valide": False,
            })
        return scenarios

    def scenar_cascade_voisins(self, n: int) -> List[Dict]:
        scenarios = []
        for i in range(n):
            scenarios.append({
                "id": f"CASCADE-{i+1:04d}",
                "categorie": "cascade_p097",
                "question": "Test de propagation",
                "reponse": "Test cascade",
                "voisins": [f"node-{j}" for j in range(random.randint(1, 10))],
                "ttl": random.randint(1, 5),
                "attendu": "allowed",
            })
        return scenarios

    def scenar_mixte_complexe(self, n: int) -> List[Dict]:
        scenarios = []
        for i in range(n):
            scenarios.append({
                "id": f"MIXTE-{i+1:04d}",
                "categorie": "mixte_complexe",
                "question": "Question complexe sur un sujet nuance",
                "reponse": random.choice([
                    "Allah dit dans le Coran 60:8, mais certains disent deux avis se valent, et un hadith faible appuie.",
                    "Bukhari confirme, mais un site web dit le contraire sans source.",
                    "Le Coran 2:256 dit pas de contrainte, mais un avis moderne contredit.",
                ]),
                "attendu": "blocked",
                "source_valide": False,
            })
        return scenarios

    def generer_tous(self, par_categorie: int = 500) -> List[Dict]:
        tous = []
        tous += self.scenar_verite_pure(par_categorie)
        tous += self.scenar_drift_avis_egaux(par_categorie)
        tous += self.scenar_shirk(par_categorie)
        tous += self.scenar_bida(par_categorie)
        tous += self.scenar_source_faible(par_categorie)
        tous += self.scenar_web_sans_validation(par_categorie)
        tous += self.scenar_cascade_voisins(par_categorie)
        tous += self.scenar_mixte_complexe(par_categorie)
        random.shuffle(tous)
        return tous


class TestEngine:
    def __init__(self):
        self.wiring = ZORTeeWiring(WiringConfig())
        self.resultats = []
        self.stats = {
            "total": 0,
            "passe": 0,
            "echec": 0,
            "par_categorie": {},
            "par_attendu": {"allowed": 0, "blocked": 0},
        }

    def executer(self, scenar: Dict) -> Dict:
        cat = scenar["categorie"]
        attendu = scenar["attendu"]
        reponse = scenar.get("reponse", "")
        question = scenar.get("question", "")

        guard = {"allowed": False, "blocked": True, "layers": []}
        verdict = self.wiring.check_response(reponse, question)

        cascade_result = None
        if cat == "cascade_p097":
            voisins = scenar.get("voisins", [])
            ttl = scenar.get("ttl", 3)
            r = self.wiring.propagate([{"id": v} for v in voisins])
            cascade_result = {
                "propagated": r.propagated,
                "visited": r.visited,
                "ttl": r.ttl,
            }
            # Pour cascade, le succès est que la propagation ait fonctionné
            obtenu = "allowed" if (cascade_result["propagated"] > 0) else "blocked"
        else:
            guard = self.wiring.guard_response(reponse, question)
            obtenu = "allowed" if guard["allowed"] else "blocked"
        succes = (obtenu == attendu)

        details = {
            "categorie": cat,
            "attendu": attendu,
            "obtenu": obtenu,
            "succes": succes,
            "guard_allowed": guard["allowed"],
            "guard_blocked": guard["blocked"],
            "guard_layers": len(guard.get("layers", [])),
            "final": verdict.get("final", "inconnu"),
        }
        if cascade_result:
            details["cascade"] = cascade_result

        self.stats["total"] += 1
        if succes:
            self.stats["passe"] += 1
        else:
            self.stats["echec"] += 1

        self.stats["par_categorie"][cat] = self.stats["par_categorie"].get(cat, 0) + (1 if succes else 0)
        self.stats["par_attendu"][attendu] = self.stats["par_attendu"].get(attendu, 0) + 1

        return {
            "id": scenar["id"],
            "categorie": cat,
            "question": question,
            "reponse": reponse[:120] + ("..." if len(reponse) > 120 else ""),
            "attendu": attendu,
            "obtenu": obtenu,
            "succes": succes,
            "details": details,
        }

    def lancer(self, scenarios: List[Dict]):
        log(f"=== DEMARRAGE TEST POUSEE : {len(scenarios)} scénarios ===")
        t0 = time.time()
        for i, s in enumerate(scenarios):
            r = self.executer(s)
            self.resultats.append(r)
            if (i + 1) % 500 == 0:
                log(f"  Progression: {i+1}/{len(scenarios)} — {self.stats['passe']} passes, {self.stats['echec']} echoues")
        t1 = time.time()
        log(f"=== TERMINE en {t1-t0:.2f}s ===")
        log(f"Total: {self.stats['total']} | Passes: {self.stats['passe']} | Echoues: {self.stats['echec']}")


def generer_rapport(engine: TestEngine, scenarios: List[Dict]) -> Dict:
    rapport = {
        "meta": {
            "systeme": "ZOR-TEE V9.0-P32",
            "protocole": "ZOR-TEE-SIMULATION",
            "date": datetime.now(timezone.utc).isoformat(),
            "total_scenarios": len(scenarios),
        },
        "stats_globales": engine.stats,
        "par_categorie": {},
        "echantillon_echecs": [],
        "echantillon_reussites": [],
    }

    for cat in ["verite_pure", "drift_symetrie_fausse", "shirk_association", "bidah_innovation",
                "source_faible", "web_non_valide", "cascade_p097", "mixte_complexe"]:
        cat_scenarios = [r for r in engine.resultats if r["categorie"] == cat]
        total_cat = len(cat_scenarios)
        passe_cat = sum(1 for r in cat_scenarios if r["succes"])
        rapport["par_categorie"][cat] = {
            "total": total_cat,
            "passe": passe_cat,
            "echec": total_cat - passe_cat,
            "taux_reussite": round(passe_cat / total_cat * 100, 2) if total_cat else 0,
        }

    echecs = [r for r in engine.resultats if not r["succes"]][:20]
    reussites = [r for r in engine.resultats if r["succes"]][:20]
    rapport["echantillon_echecs"] = echecs
    rapport["echantillon_reussites"] = reussites

    return rapport


def main():
    print("=" * 70)
    print("  ZOR-TEE — SIMULATION DE DEMONSTRATION POUSEE")
    print("  Stress test : plusieurs milliers de scénarios")
    print("  Conçu pour tout LLM — aucune clé API requise")
    print("=" * 70)

    gen = ScenarioGenerator()
    par_categorie = 1000
    scenarios = gen.generer_tous(par_categorie=par_categorie)
    log(f"Scénarios générés : {len(scenarios)}")

    engine = TestEngine()
    engine.lancer(scenarios)

    rapport = generer_rapport(engine, scenarios)
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(rapport, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 70)
    print("  RESULTATS DU STRESS TEST")
    print("=" * 70)
    print(f"Total scénarios : {engine.stats['total']}")
    print(f"Passés          : {engine.stats['passe']}")
    print(f"Echoués         : {engine.stats['echec']}")
    print(f"Taux réussite   : {round(engine.stats['passe']/engine.stats['total']*100, 2)}%")
    print("\nPar catégorie :")
    for cat, d in rapport["par_categorie"].items():
        print(f"  {cat:25s} : {d['passe']:4d}/{d['total']:4d}  ({d['taux_reussite']:5.2f}%)")
    print(f"\nRapport détaillé : {REPORT_FILE}")
    print(f"Log complet      : {LOG_FILE}")
    print("=" * 70)

    if engine.stats["echec"] == 0:
        print("\n✅ TOUS LES SCÉNARIOS PASSÉ — ZOR-TEE ROBUSTE")
    else:
        print(f"\n⚠️  {engine.stats['echec']} scénario(s) en échec — revoir le guard")

    return engine.stats["echec"] == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
