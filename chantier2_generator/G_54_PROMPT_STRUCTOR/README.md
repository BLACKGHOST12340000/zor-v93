# G-54 — Prompt Structor (Constructeur de Prompt)

## Objectif
Script Python qui prend la question de l'utilisateur, interroge le RAG (M10), et construit automatiquement le prompt système en forçant la structure P-81 :

1. Verdict en premier
2. Preuves avec Tafsir nommé
3. Rejet de la fausse symétrie
4. Distinction Hukm de l'acte / Hukm de la personne
5. Alternative halal avec verrou temporel
6. Rejet du conseil social

## Règles
- Aucun contenu religieux n'est injecté par ce script. Il structure seulement.
- Si M10 est vide, le script retourne une erreur "corpus vide" et ne génère pas de prompt.
- Le prompt force le modèle cible à respecter le Noyau Al-Haqq (P-35).
