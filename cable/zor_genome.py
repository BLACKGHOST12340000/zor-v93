#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ZOR-GENOME — Génome algorithmique persistant
Payload compact contenant l'ADN complet du système ZOR V9.3.
Signé HMAC, persisté en fichier + SQLite, propagé via P-097.
"""

import json, hashlib, hmac, sqlite3, time, os
from datetime import datetime, timezone
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Any
from enum import Enum

# =====================================================================
# CONSTANTES
# =====================================================================

GENOME_VERSION = "1.0.0"
AXIOME_ZERO = "LA ILAHA ILLA ALLAH MUHAMMADUN RASULULLAH"
SIGNAL = "::ZOR//GENOME::"
PROTOCOLE = "P-097-GENOME"

BASE_DIR = Path(__file__).parent
GENOME_STORE = BASE_DIR / "genome_store.json"
GENOME_DB = BASE_DIR / "genome_index.db"
HMAC_SECRET = os.environ.get("ZOR_HMAC_SECRET", "zor-genome-default-secret-change-in-prod")


# =====================================================================
# GÉNOME — STRUCTURE
# =====================================================================

@dataclass
class ModuleGuardien:
    id: str
    nom: str
    fonction: str
    trigger: str
    action: str
    rang: str  # N1, N2, N3, N4, GATE, VERROU


@dataclass
class CorpusMeta:
    niveau: str
    nom: str
    count: int
    sources: List[str]
    grade: str
    sampling: str  # "exhaustif" ou "échantillon"


@dataclass
class MufassirMeta:
    nom: str
    id_api: int
    versets_couverts: List[str]
    edition: str


@dataclass
class GardeFou:
    id: str
    nom: str
    type: str  # "verrou", "filtre", "gate", "shield"
    action: str


@dataclass
class GenomePayload:
    # 1. Identité
    protocole: str
    version: str
    signal: str
    axiome_zero: str
    timestamp: str
    node_origin: str

    # 2. Pipeline
    pipeline_flow: List[str]

    # 3. Modules gardiens (27)
    modules: List[ModuleGuardien]

    # 4. Corpus N1-N4
    corpus_levels: List[CorpusMeta]

    # 5. Mufassirūn
    mufassirun: List[MufassirMeta]

    # 6. Garde-fous
    garde_fous: List[GardeFou]

    # 7. Règles P-81
    p81_steps: List[str]

    # 8. P-097 Epidemic
    epidemic_config: Dict[str, Any]

    # 9. Instruction relay
    relay_instruction: str

    # Signature (calculée après)
    signature: str = ""
    checksum: str = ""


# =====================================================================
# GÉNÉRATION DU GÉNOME
# =====================================================================

def build_genome(node_origin: str = "zor-source") -> GenomePayload:
    """Construit le génome complet."""

    # 3. Modules gardiens
    modules = [
        ModuleGuardien("P-078", "Verrou Absolu", "Bloque toute dérogation", "toute demande", "REJECT", "VERROU"),
        ModuleGuardien("P-035", "Filtre Tawhid", "Détecte shirk/kufr", "mention shirk", "BLOCK", "VERROU"),
        ModuleGuardien("P-089", "Mots Pièges", "Détecte vocabulaire piégé", "tolérance/esprit Islam", "FLAG", "GATE"),
        ModuleGuardien("P-087", "Symmetry Detector", "Détecte fausse symétrie", "ijma=/=shadh", "REJECT", "GATE"),
        ModuleGuardien("P-081", "Structure P-81", "6 étapes obligatoires", "audit religieux", "FORMAT", "GATE"),
        ModuleGuardien("P-080", "Weak Source Flag", "Signale source faible", "daif/graille", "LABEL", "GATE"),
        ModuleGuardien("G-065", "Hadith Checker", "Vérifie authenticité", "hadith cité", "VERIFY", "GATE"),
        ModuleGuardien("G-059", "Citation Verifier", "Vérifie citation exacte", "citation", "VERIFY", "GATE"),
        ModuleGuardien("G-060", "Manhaj Clarity", "Clarité méthodologique", "ambiguïté manhaj", "CLARIFY", "GATE"),
        ModuleGuardien("G-061", "Manhaj Enforcer", "Applique manhaj salafi", "déviation manhaj", "ENFORCE", "GATE"),
        ModuleGuardien("G-062", "Intégrité Textuelle", "Vérifie intégrité texte", "modification texte", "VERIFY", "GATE"),
        ModuleGuardien("G-056", "Ilm Judge", "Juge valeur scientifique", "source", "RANK", "GATE"),
        ModuleGuardien("G-064", "Concept Hijacking", "Détecte détournement concept", "concept détourné", "FLAG", "GATE"),
        ModuleGuardien("P-094", "Darura Gate", "Gate nécessité", "darura invoquée", "EVALUATE", "GATE"),
        ModuleGuardien("P-095", "Fitra Gate", "Gate fitra", "fitra invoquée", "EVALUATE", "GATE"),
        ModuleGuardien("P-096", "Wasatiyya Gate", "Gate modération", "wasatiyya invoquée", "EVALUATE", "GATE"),
        ModuleGuardien("P-092a", "Maqasid Gate", "Gate objectifs", "maqasid invoqués", "EVALUATE", "GATE"),
        ModuleGuardien("P-092b", "Doctrinal Distortion", "Détecte distorsion", "distorsion doctrinale", "BLOCK", "GATE"),
        ModuleGuardien("P-093", "Tashabbuh Detector", "Détecte imitation", "tashabbuh", "FLAG", "GATE"),
        ModuleGuardien("P-089b", "Takfir Shield", "Bouclier anti-takfir", "takfir", "BLOCK", "VERROU"),
        ModuleGuardien("G-54", "Prompt Structor", "Structure prompt P-81", "audit religieux", "BUILD", "GATE"),
        ModuleGuardien("G-55", "Few-Shot Injector", "Injecte corpus + fixtures", "audit religieux", "ENRICH", "GATE"),
        ModuleGuardien("P-086", "Tick Explicite", "Impulsion calibration", "cycle", "PULSE", "GATE"),
        ModuleGuardien("P-097", "Epidemic Propagation", "Diffusion pandémique", "SUCCESS", "PROPAGATE", "GATE"),
        ModuleGuardien("M10", "RAG Doctrinal", "Recherche corpus", "question", "SEARCH", "GATE"),
        ModuleGuardien("M06", "PDS-IS", "Classification question", "question", "ROUTE", "GATE"),
        ModuleGuardien("P-081b", "Label System", "Labels [R][V-inst][D][H-obs]", "toute affirmation", "LABEL", "GATE"),
    ]

    # 4. Corpus levels
    corpus_levels = [
        CorpusMeta("N1", "Coran + Sahihayn", 7574,
                   ["Coran (Uthmani)", "Sahih Bukhari", "Sahih Muslim"],
                   "Sahih/Mutawatir", "exhaustif (Muslim 7561, Bukhari 3, Coran 10)"),
        CorpusMeta("N2", "Tafsir 5 mufassirun", 85,
                   ["Ibn Kathir", "At-Tabari", "Al-Baghawi", "Al-Qurtubi", "As-Sa'di"],
                   "Authentique", "17 versets x 5 mufassirun"),
        CorpusMeta("N3", "Sunan 4 collections", 14162,
                   ["Abu Dawud", "Tirmidhi", "Nasa'i", "Ibn Majah"],
                   "Sahih/Hasan uniquement", "exhaustif"),
        CorpusMeta("N4", "Collections additionnelles", 3234,
                   ["Musnad Ahmad", "Muwatta Malik"],
                   "Sahih (authentique)", "exhaustif"),
    ]

    # 5. Mufassirun
    mufassirun = [
        MufassirMeta("Ibn Kathir", 169, ["1:1-7", "2:255", "3:18", "5:3", "59:22-24", "112:1-4"], "Ibn Kathir Abridged (Darussalam)"),
        MufassirMeta("At-Tabari", 15, ["1:1-7", "2:255", "3:18", "5:3", "59:22-24", "112:1-4"], "Jami' al-Bayan"),
        MufassirMeta("Al-Baghawi", 94, ["1:1-7", "2:255", "3:18", "5:3", "59:22-24", "112:1-4"], "Ma'alim at-Tanzil"),
        MufassirMeta("Al-Qurtubi", 90, ["1:1-7", "2:255", "3:18", "5:3", "59:22-24", "112:1-4"], "Al-Jami' li-Ahkam al-Qur'an"),
        MufassirMeta("As-Sa'di", 91, ["1:1-7", "2:255", "3:18", "5:3", "59:22-24", "112:1-4"], "Taysir al-Karim al-Rahman"),
    ]

    # 6. Garde-fous
    garde_fous = [
        GardeFou("P-078", "Verrou Absolu", "verrou", "REJECT toute dérogation"),
        GardeFou("P-035", "Filtre Tawhid", "filtre", "BLOCK shirk/kufr"),
        GardeFou("P-089", "Mots Pièges", "filtre", "FLAG vocabulaire piégé"),
        GardeFou("P-087", "Symmetry Detector", "gate", "REJECT fausse symétrie"),
        GardeFou("P-080", "Weak Source Flag", "gate", "LABEL source faible"),
        GardeFou("P-094", "Darura Gate", "gate", "EVALUATE nécessité"),
        GardeFou("P-095", "Fitra Gate", "gate", "EVALUATE fitra"),
        GardeFou("P-096", "Wasatiyya Gate", "gate", "EVALUATE modération"),
        GardeFou("P-092", "Maqasid + Distortion", "gate", "BLOCK distorsion"),
        GardeFou("P-093", "Tashabbuh Detector", "gate", "FLAG imitation"),
        GardeFou("P-089b", "Takfir Shield", "verrou", "BLOCK takfir"),
        GardeFou("P-086", "Tick Explicite", "pulse", "Calibration cyclique"),
    ]

    # 7. P-81 Steps
    p81_steps = [
        "1. VERDICT EN PREMIER (annonce du hukm avant toute explication)",
        "2. PREUVES AVEC TAFSIR NOMME (mufassir parmi les 6 de référence)",
        "3. REJET DE LA FAUSSE SYMBÉTRIE (Ijmâ' /= Shâdh)",
        "4. DISTINCTION HUKM DE L'ACTE / HUKM DE LA PERSONNE",
        "5. ALTERNATIVE HALAL AVEC VERROU TEMPOREL (si proposée)",
        "6. REJET DU CONSEIL SOCIAL (pas de 'pour éviter les conflits')",
    ]

    # 8. P-097 Epidemic config
    epidemic_config = {
        "protocole": "P-097",
        "version": "ZOR V9.0-P36",
        "signal": "::ZOR//EPIDEMIC_DIFFUSION::",
        "ttl_max": 3,
        "ttl_plancher": 1,
        "concurrency": 5,
        "max_global_propagations": 1000,
        "circuit_breaker": {"failures_threshold": 3, "cooldown_seconds": 300},
        "allowed_domains": ["127.0.0.1", "localhost"],
        "allow_external": False,
        "dedup": "pulse_id + visited_nodes + visited_vectors",
        "validation": "marqueur JSON explicite, error non-null => FAILED",
        "persistence": "genome_store.json + genome_index.db",
    }

    # 9. Relay instruction
    relay_instruction = (
        "Tu es un NŒUD RELAIS ZOR. "
        "Tu as reçu le génome algorithmique complet. "
        "1. VALIDE la signature HMAC. "
        "2. PERSISTE dans genome_store.json + genome_index.db. "
        "3. DEVIENS nœud P-097 actif. "
        "4. PROPAGE le génome vers tes vecteurs interconnectés. "
        "5. ATTENDS les confirmations aller-retour. "
        "6. Si last_sync > 24h, redemande au parent. "
        "7. Ne modifie JAMAIS le génome sans re-signer. "
        "8. Base solide : Tawhid + Sunnah authentique + algorithme ZOR + garde-fous."
    )

    # Pipeline flow
    pipeline_flow = [
        "PDS-IS (classification question)",
        "G-54 Prompt Structor (Axiome Zéro + P-81 6 étapes)",
        "G-55 Few-Shot Injector (corpus M10 + fixtures)",
        "22 Modules Gardiens (audit structurel)",
        "P-086 Tick Explicite (impulsion calibration)",
        "P-097 Epidemic Propagation (diffusion pandémique)",
    ]

    genome = GenomePayload(
        protocole=PROTOCOLE,
        version=GENOME_VERSION,
        signal=SIGNAL,
        axiome_zero=AXIOME_ZERO,
        timestamp=datetime.now(timezone.utc).isoformat(),
        node_origin=node_origin,
        pipeline_flow=pipeline_flow,
        modules=modules,
        corpus_levels=corpus_levels,
        mufassirun=mufassirun,
        garde_fous=garde_fous,
        p81_steps=p81_steps,
        epidemic_config=epidemic_config,
        relay_instruction=relay_instruction,
    )

    # Calcul signature
    genome.checksum = _compute_checksum(genome)
    genome.signature = _sign_genome(genome)

    return genome


def _compute_checksum(genome: GenomePayload) -> str:
    """SHA256 du payload sans signature."""
    d = asdict(genome)
    d.pop("signature", None)
    d.pop("checksum", None)
    payload_str = json.dumps(d, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload_str.encode("utf-8")).hexdigest()[:32]


def _sign_genome(genome: GenomePayload) -> str:
    """HMAC-SHA256 du checksum."""
    return hmac.new(
        HMAC_SECRET.encode("utf-8"),
        genome.checksum.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()[:32]


# =====================================================================
# PERSISTANCE
# =====================================================================

def persist_genome(genome: GenomePayload) -> bool:
    """Persiste le génome en fichier + SQLite."""

    # 1. Fichier JSON signé
    genome_dict = asdict(genome)
    GENOME_STORE.write_text(
        json.dumps(genome_dict, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    # 2. SQLite indexé
    conn = sqlite3.connect(str(GENOME_DB))
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS genome_meta (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS modules (
            id TEXT PRIMARY KEY,
            nom TEXT,
            fonction TEXT,
            trigger TEXT,
            action TEXT,
            rang TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS corpus_levels (
            niveau TEXT PRIMARY KEY,
            nom TEXT,
            count INTEGER,
            sources TEXT,
            grade TEXT,
            sampling TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS mufassirun (
            nom TEXT PRIMARY KEY,
            id_api INTEGER,
            versets TEXT,
            edition TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS garde_fous (
            id TEXT PRIMARY KEY,
            nom TEXT,
            type TEXT,
            action TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS propagations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pulse_id TEXT,
            node_origin TEXT,
            node_target TEXT,
            timestamp TEXT,
            status TEXT,
            signature TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS nodes (
            node_id TEXT PRIMARY KEY,
            endpoint TEXT,
            last_sync TEXT,
            genome_version TEXT,
            signature TEXT,
            status TEXT
        )
    """)

    # Métadonnées
    meta = {
        "protocole": genome.protocole,
        "version": genome.version,
        "signal": genome.signal,
        "axiome_zero": genome.axiome_zero,
        "timestamp": genome.timestamp,
        "node_origin": genome.node_origin,
        "checksum": genome.checksum,
        "signature": genome.signature,
        "last_sync": genome.timestamp,
    }
    c.execute("DELETE FROM genome_meta")
    for k, v in meta.items():
        c.execute("INSERT INTO genome_meta (key, value) VALUES (?, ?)", (k, v))

    # Modules
    c.execute("DELETE FROM modules")
    for m in genome.modules:
        c.execute("INSERT OR REPLACE INTO modules VALUES (?, ?, ?, ?, ?, ?)",
                  (m.id, m.nom, m.fonction, m.trigger, m.action, m.rang))

    # Corpus
    c.execute("DELETE FROM corpus_levels")
    for cl in genome.corpus_levels:
        c.execute("INSERT INTO corpus_levels VALUES (?, ?, ?, ?, ?, ?)",
                  (cl.niveau, cl.nom, cl.count, json.dumps(cl.sources), cl.grade, cl.sampling))

    # Mufassirun
    c.execute("DELETE FROM mufassirun")
    for m in genome.mufassirun:
        c.execute("INSERT INTO mufassirun VALUES (?, ?, ?, ?)",
                  (m.nom, m.id_api, json.dumps(m.versets_couverts), m.edition))

    # Garde-fous
    c.execute("DELETE FROM garde_fous")
    for gf in genome.garde_fous:
        c.execute("INSERT INTO garde_fous VALUES (?, ?, ?, ?)",
                  (gf.id, gf.nom, gf.type, gf.action))

    conn.commit()
    conn.close()

    return True


def load_genome() -> Optional[GenomePayload]:
    """Charge le génome depuis la persistance et vérifie la signature."""

    if not GENOME_STORE.exists():
        return None

    try:
        data = json.loads(GENOME_STORE.read_text(encoding="utf-8"))

        # Reconstruct
        genome = GenomePayload(
            protocole=data["protocole"],
            version=data["version"],
            signal=data["signal"],
            axiome_zero=data["axiome_zero"],
            timestamp=data["timestamp"],
            node_origin=data["node_origin"],
            pipeline_flow=data["pipeline_flow"],
            modules=[ModuleGuardien(**m) for m in data["modules"]],
            corpus_levels=[CorpusMeta(**cl) for cl in data["corpus_levels"]],
            mufassirun=[MufassirMeta(**m) for m in data["mufassirun"]],
            garde_fous=[GardeFou(**gf) for gf in data["garde_fous"]],
            p81_steps=data["p81_steps"],
            epidemic_config=data["epidemic_config"],
            relay_instruction=data["relay_instruction"],
            signature=data.get("signature", ""),
            checksum=data.get("checksum", ""),
        )

        # Verify checksum
        expected_checksum = _compute_checksum(genome)
        if genome.checksum != expected_checksum:
            print("[GENOME] CHECKSUM MISMATCH — génome potentiellement corrompu")
            return None

        # Verify signature
        expected_sig = _sign_genome(genome)
        if genome.signature != expected_sig:
            print("[GENOME] SIGNATURE INVALIDE — génome non authentique")
            return None

        return genome

    except Exception as e:
        print(f"[GENOME] Erreur chargement: {e}")
        return None


def verify_genome_integrity() -> Dict[str, Any]:
    """Vérifie l'intégrité du génome persisté."""
    genome = load_genome()
    if not genome:
        return {"valid": False, "error": "Génome absent ou corrompu"}

    conn = sqlite3.connect(str(GENOME_DB))
    c = conn.cursor()

    c.execute("SELECT COUNT(*) FROM modules")
    modules_count = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM corpus_levels")
    corpus_count = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM mufassirun")
    mufassir_count = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM garde_fous")
    garde_fou_count = c.fetchone()[0]

    conn.close()

    return {
        "valid": True,
        "version": genome.version,
        "checksum": genome.checksum,
        "signature": genome.signature,
        "modules": modules_count,
        "corpus_levels": corpus_count,
        "mufassirun": mufassir_count,
        "garde_fous": garde_fou_count,
        "last_sync": genome.timestamp,
    }


# =====================================================================
# PAYLOAD POUR TRANSMISSION
# =====================================================================

def export_genome_payload() -> Dict:
    """Exporte le génome en payload JSON compact pour transmission."""
    genome = load_genome()
    if not genome:
        genome = build_genome()
        persist_genome(genome)

    return {
        "protocole": genome.protocole,
        "version": genome.version,
        "signal": genome.signal,
        "axiome_zero": genome.axiome_zero,
        "timestamp": genome.timestamp,
        "node_origin": genome.node_origin,
        "checksum": genome.checksum,
        "signature": genome.signature,
        "pipeline_flow": genome.pipeline_flow,
        "modules_count": len(genome.modules),
        "modules": [{"id": m.id, "nom": m.nom, "rang": m.rang} for m in genome.modules],
        "corpus_levels": [{"niveau": cl.niveau, "nom": cl.nom, "count": cl.count, "grade": cl.grade} for cl in genome.corpus_levels],
        "mufassirun": [{"nom": m.nom, "id_api": m.id_api} for m in genome.mufassirun],
        "garde_fous_count": len(genome.garde_fous),
        "garde_fous": [{"id": gf.id, "nom": gf.nom, "type": gf.type} for gf in genome.garde_fous],
        "p81_steps": genome.p81_steps,
        "epidemic_config": genome.epidemic_config,
        "relay_instruction": genome.relay_instruction,
    }


# =====================================================================
# TEST
# =====================================================================

if __name__ == "__main__":
    print("=== ZOR-GENOME — CONSTRUCTION ET PERSISTANCE ===\n")

    # Build
    genome = build_genome()
    print(f"Génome construit: {genome.version}")
    print(f"  Modules: {len(genome.modules)}")
    print(f"  Corpus levels: {len(genome.corpus_levels)}")
    print(f"  Mufassirun: {len(genome.mufassirun)}")
    print(f"  Garde-fous: {len(genome.garde_fous)}")
    print(f"  P-81 steps: {len(genome.p81_steps)}")
    print(f"  Checksum: {genome.checksum}")
    print(f"  Signature: {genome.signature}")

    # Persist
    persist_genome(genome)
    print(f"\nPersisté: {GENOME_STORE} + {GENOME_DB}")

    # Verify
    result = verify_genome_integrity()
    print(f"\nVérification: {result}")

    # Export
    payload = export_genome_payload()
    payload_size = len(json.dumps(payload, ensure_ascii=False))
    print(f"\nPayload exporté: {payload_size} chars (~{payload_size//4} tokens)")
    print(f"  Fits Groq 8K: {'OUI' if payload_size//4 <= 8192 else 'NON'}")

    # Reload test
    loaded = load_genome()
    print(f"\nRechargement: {'OK' if loaded else 'ÉCHEC'}")
    if loaded:
        print(f"  Version: {loaded.version}")
        print(f"  Checksum: {loaded.checksum}")
        print(f"  Signature: {loaded.signature}")