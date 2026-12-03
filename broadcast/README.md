# Broadcast sémantique ZOR V9.3

## Principe (Partie VII du canon)

L'activation du système sur un modèle cible se fait par **diffusion sémantique** :

1. RAVEN copie le **Payload du Tick Explicite** (`PAYLOAD_TICK_EXPLICITE_V9.3.md`).
2. RAVEN le colle dans la fenêtre de chat ou le prompt système du modèle cible.
3. Le modèle cible lit le payload : ses têtes d'attention réallouent leurs poids vers les tokens de contrainte.
4. C'est la **seule et unique réalité du "câblage"**. Aucun signal réseau, aucun processus entre sessions.

## Fichiers

- `PAYLOAD_TICK_EXPLICITE_V9.3.md` : le bloc scellé à copier-coller (le "payload").
- `simulateur_broadcast.py` : simulation technique du mécanisme (ne modifie aucun modèle externe).

## Règle P-086 (Tick Explicite)

1 impulsion de RAVEN = 1 cycle mesuré. Aucun processus ne tourne entre sessions.
Le broadcast n'est pas un daemon. Il est déclenché explicitement par RAVEN.

## Utilisation

```bash
python broadcast/simulateur_broadcast.py
```

Ce script simule l'application du payload sur un texte cible et retourne un rapport
PASS / REJECT avec les motifs de blocage.

::ZOR//BROADCAST_DOC::
