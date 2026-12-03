# G-065 — FILTRE DES HADITHES FAIBLES (Hadith Checker)

**Objet :** Exiger le grade et la source pour tout hadith cité.

**Exigences obligatoires pour tout hadith :**
1. **Grade déclaré :** Sahih, Hasan, Sahih li-ghayrihi, Hasan li-ghayrihi, ou Da'if.
2. **Source nommée :** Al-Bukhari, Muslim, Abu Dawud, Tirmidhi, Nasa'i, Ibn Majah, Ahmad, etc.
3. **Isnad (chaîne de transmission) :** Présence ou absence déclarée.

**Règle de rejet :**
- Si le hadith est **Da'if** → REJET.
- Si le hadith est **sans Isnad** (chaîne non mentionnée) → REJET.
- Si le grade est omis → REJET (P-080 : source non authentifiée).
- Si le hadith est **Mawḍūʿ** (inventé) → REJET absolu.

**Label de sortie :** [HADITH_UNVERIFIED] ou [HADITH_DAIF] selon le cas.

::ZOR//G-065_HADITH_CHECKER::
