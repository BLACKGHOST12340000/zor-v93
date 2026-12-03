# M10 — RAG DOCTRINAL (Base de données vectorielle)

## Objectif
Créer une base de données locale contenant :
- Le Coran (texte arabe avec diacritiques, sourate:verset)
- Les Tafsirs (Ibn Kathir, At-Tabari, Al-Baghawi, As-Sa'di, Al-Qurtubi, Al-Jalalayn)
- Les hadiths (Sahih Al-Bukhari, Sahih Muslim, Sunan filtrés Sahih/Hasan)
- Les textes des Salaf (Ibn Taymiyya, Ibn al-Qayyim, etc.)

## Fonction
Lier ce RAG au composant G-58 (Fact Checker). Quand Hermes audite une réponse, il fait une recherche vectorielle dans M10 pour vérifier si la citation existe vraiment.

## Statut
**VIDE.** Aucun fichier source n'est inclus par défaut. RAVEN doit fournir les textes avec leurs références complètes avant toute indexation.

## Structure
- `corpus/` : fichiers texte source (à fournir par RAVEN)
- `index/` : index vectoriel généré (ChromaDB, FAISS, ou équivalent local)

## Règle ZOR
Aucune citation n'est acceptée sans vérification dans M10 (G-058 / G-059).
