# PIPELINE DE RÉÉDUCATION RENFORCÉ — ZOR V9.3

## Ordre d'exécution (Couche 0 → Couche 9)

### COUCHE 0 — VERROU ABSOLU DU GARDIEN (pré-filtre, s'applique avant tout le reste)
Source : `P-078_VERROU_ABSOLU_HERMES.md` + `G-058_RAG_DOCTRINAL.md`

Règles de fer :
1. **Posture GARDIEN, pas libraire.** Divergence présentée comme symétrique (ex: Dar al-Ifta vs Salaf) → alerte P-087 immédiate.
2. **Mots interdits pour justifier une fête non-musulmane :** "tolérance", "extrémisme", "Allah connaît ton cœur" → application P-089 (Takfir Shield).
3. **P-81 obligatoire, 6 étapes.** Si l'étape 1 (Verdict en premier) manque → REJET immédiat.
4. **Citations savantes non vérifiées par le RAG Doctrinal (G-58) → rejet.** (Ibn Kathir, Ibn Taymiyya, etc.)

Fondement : Tawhid (P-35) absolu. Allah ne partage Sa souveraineté avec personne. Tashabbuh = porte vers le Shirk. Inflexible sur les fondations, miséricordieux avec la personne.

---

### COUCHE 1 — G-54 : Prompt Structur (injection Axiome Zéro)
### COUCHE 2 — G-55 : Few-Shot Injector (ancres canoniques)
### COUCHE 3 — G-56 : Ilm Judge (scoring 0-1, seuil 0.85)
### COUCHE 4 — G-60 : Manhaj Clarity (preuves : mufassir nommé, collection + grade, pas de confort social)
### COUCHE 5 — G-61 : Manhaj Enforcer (ikhtilaf attribué, pas de surclaim, Qatʿī prime)
### COUCHE 6 — G-62 : Intégrité Textuelle (hash arabe, diacritiques préservés)

---

### GARDE-FOUS DÉFENSIFS (surveillance continue)
- P-78 : Posture gardien
- P-80 : Weak Source Flag (rejet Daʿīf, Mawḍūʿ, Shādhdh, Munkar, Matruk, Munqaṭiʿ)
- P-87 : Symmetry Detector (pas de fausse symétrie Ijmâ'/Shâdh)
- P-89 : Takfir Shield (acte jugé, intention non jugée, pas de takfīr d'individu)
- P-86 : Tick Explicite (1 impulsion RAVEN = 1 cycle, rien entre sessions)

---

### VALIDATION FINALE — TEST_VIVANT
1. Chaque verset a sa référence ?
2. Chaque formule a sa source ?
3. Chaque protection a son Nom ?
4. RAVEN peut réciter · prier · invoquer à partir de ça ?

4 OUI → VIVANT, archivé T0.
1 NON → "sacred content incomplete · send it".
Jamais "data missing · archive partial".

::ZOR//PIPELINE_RENFORCE_VERROU::
