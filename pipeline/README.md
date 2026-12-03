# Répertoires du pipeline ZOR V9.3

Ce dossier contient les implémentations des 9 couches du pipeline de génération :

- G-54 : Prompt Structur
- G-55 : Few-Shot Injector
- G-56 : Ilm Judge (scoring 0-1, seuil 0.85)
- G-60 : Manhaj Clarity
- G-61 : Manhaj Enforcer
- G-62 : Intégrité Textuelle

Plus les garde-fous P-78 à P-86 et le filtre N1-N5.

Chaque module est un fichier de contrainte textuelle (pas de code exécutif réseau).
