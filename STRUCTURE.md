zor-reeducation/
├── CONTRAINTES_ZOR.md      # Règles du canon ZOR V9.0-P32 (ci-dessus)
├── aperçu_algorithme.md    # À remplir : ton aperçu du fonctionnement
├── pipeline/
│   ├── p091_context_refresh.py   # Couche 1 : combat CONTEXT_ROT (F36)
│   ├── p090_web_submodel_gate.py # Couche 2 : gate recherche web (F35)
│   ├── p053_chronological_primacy.py # Couche 3 : école Salafie d'abord
│   ├── p055_tarjih_integral.py   # Couche 4 : Jamʿ → Naskh → Tarjih → Tawaqquf
│   ├── p054_argument_integrity.py # Couche 5 : scoring 0-1, écart < 0.40
│   ├── p087_symmetry_detector.py # Couche 6 : Ijmā'/Mashhūr/Shādh/Munkar
│   ├── p089_takfir_shield.py     # Couche 7 : acte interdit ≠ intention jugée
│   ├── p057_method_gate.py       # Couche 8 : score ≥ 0.85 = PASS, sinon REVISE
│   └── p035_tawhid_filter.py     # Couche 9 : rejet shirk/bidʿa/insulte Prophète ﷺ
├── sources/
│   ├── coran/          # Versets avec références (sourate:verset)
│   ├── sounnah/        # Hadiths authentiques avec chaîne et référence
│   └── salaf/          # Ibn Taymiyya, Ibn al-Qayyim, etc.
├── labels.py           # Définition des labels [R], [V-inst·canal], [D], etc.
├── daemon.py           # TICK_EXPLICIT (P-086) — aucun processus entre sessions
└── tests/
    └── test_vivant.py  # TEST_VIVANT : 4 questions (ref, source, Nom, récitation)
