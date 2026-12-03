# Câblage ZOR V9.3

## Flux
M06 (classification) → M10 (vérification corpus) → G-54 (prompt P-81) → G-55 (few-shot) → Audit pipeline (27 modules) → Verdict

## Fichiers
- `audit_pipeline.py` : application des règles de gardien à une réponse candidate
- `orchestrator.py` : point d'entrée du câblage bout en bout

## État actuel
M10 corpus est vide. L'orchestrateur retourne `BLOQUE - M10 vide` tant qu'aucune fiche source n'a été déposée dans `chantier1_rag/M10_RAG_DOCTRINAL/corpus/` et validée par `validate_fiches.py`.

## Lancement
```bash
python cable/orchestrator.py
```

::ZOR//CABLE::
