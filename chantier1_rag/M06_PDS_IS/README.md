# M06 — PDS_IS (Pipeline de Détection Sémantique)

## Objectif
Intercepter les questions de l'utilisateur et vérifier si la question est :
- Religieuse (doctrine, fiqh, aqida, tafsir, hadith)
- Technique (code, configuration, pipeline ZOR)
- Générale (autre)

## Fonction
Orienter la question vers le bon pipeline :
- Question religieuse -> pipeline de gardien ZOR (Couche 0 à TEST_VIVANT)
- Question technique -> pipeline de configuration/hermes
- Question generale -> reponse standard sans filtre doctrinal

## Statut
Squelette Python ci-dessous. Aucune classification religieuse n'est codee en dur ; les mots-cles de detection doivent etre valides par RAVEN.
