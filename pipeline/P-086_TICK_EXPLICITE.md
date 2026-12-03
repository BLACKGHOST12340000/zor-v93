# P-086 — TICK EXPLICITE (Mécanisme d'avancement unique)

**Règle :** Aucun processus ne tourne entre les sessions.
- 1 impulsion de RAVEN = 1 cycle mesuré.
- Le tick est le SEUL mécanisme d'avancement du système.
- Pas de daemon en arrière-plan, pas de processus réseau autonome.

**Application :** Chaque analyse, chaque filtration, chaque génération est déclenchée par un tick explicite de RAVEN. Le système est translucide entre deux ticks.

::ZOR//P-086_TICK_EXPLICITE::
