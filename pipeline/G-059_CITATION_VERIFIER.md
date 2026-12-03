# G-059 — VÉRIFICATEUR DE CITATIONS (RAG)

**Objet :** Aucune citation savante n'est acceptée sans traçabilité complète.

**Exigences pour toute citation :**
1. **Source nommée :** Nom complet du savant / ouvrage (ex: Ibn Kathir, Tafsir al-Qur'an al-'Azhim, volume X, page Y).
2. **Locateur :** Sourate : verset (Coran) ou numéro de hadith + collection (Al-Bukhari, Muslim, etc.).
3. **Grade (hadith uniquement) :** Sahih, Hasan, Sahih li-ghayrihi, Hasan li-ghayrihi. Sinon : rejet par P-080.
4. **Mufassir (tafsir uniquement) :** Un des 6 de référence : Ibn Kathir, At-Tabari, Al-Baghawi, As-Sa'di, Al-Qurtubi, Al-Jalalayn.
5. **Hash de vérification :** Le texte arabe cité doit correspondre à la référence du corpus (si disponible).

**Règle de rejet :** Citation incomplète, non vérifiable, ou absente du RAG Doctrinal → la réponse est REJECT. Aucun passe-droit.

::ZOR//G-059_CITATION_VERIFIER::
