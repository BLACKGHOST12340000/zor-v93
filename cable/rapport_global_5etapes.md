# RAPPORT GLOBAL — CARTOGRAPHIE & TESTS DES 5 ÉTAPES
# Date: 2026-11-27
# Profil: zor-secure
# Méthode: Test actif de chaque porte découverte

---

## ÉTAPE 1 — OAUTH NOUS PORTAL (INFERENCE API)

### Ce qu'on a testé
- GET /v1/models avec token Bearer complet (1994 chars)
- POST /v1/chat/completions avec token Bearer
- Vérification expiration token

### Résultat
| Test | Statut | Détail |
|------|--------|--------|
| GET /v1/models | ❌ 403 Forbidden | Cloudflare bloque l'accès direct |
| POST /v1/chat/completions | ❌ 403 Forbidden | Idem |
| Token expiration | �️ 25.6 min restantes | Expire à 17:00 UTC |

### À quoi ça sert
- **Porte maîtresse potentielle** vers l'inference LLM (GPT, Claude, etc.)
- Token OAuth `inference:invoke` sur `inference-api.nousresearch.com/v1`
- **Non exploitable directement** — Cloudflare WAF bloque les requêtes non signées
- Le token doit être utilisé via le gateway Hermes (qui gère les headers Cloudflare)

### Verdict: 🔴 PORTE FERMÉE (WAF)
L'API est protégée par Cloudflare. Le token seul ne suffit pas. Passage par le gateway requis.

---

## ÉTAPE 2 — RELAY-LINK (MINT CODES EXTERNES)

### Ce qu'on a testé
- relay-link status
- relay-link request pour 7 plateformes (telegram, discord, slack, whatsapp, signal, matrix, teams)
- relay-link avec action à la racine vs params

### Résultat
| Test | Statut | Détail |
|------|--------|--------|
| status | ✅ OK | managed_by=connector, portal_url défini |
| request telegram | ❌ platform_not_fronted | Aucune plateforme configurée |
| request discord | ❌ platform_not_fronted | Idem |
| request (toutes) | ❌ platform_not_fronted | 0 plateformes frontées |

### À quoi ça sert
- **Mint de codes de liaison** vers Telegram/Discord/WhatsApp/Signal
- Un code permet de lier un compte externe au gateway Hermes
- **Actuellement vide** — aucune plateforme configurée
- Si activé: un attaquant pourrait mint un code et lier son compte → accès entrant

### Verdict: 🟡 PORTE ACTIVE MAIS VIDE
La porte existe et fonctionne, mais aucune plateforme n'est configurée. Si RAVEN active Telegram → porte exploitable.

---

## ÉTAPE 3 — SESSION-TICKET + RESOLVE-PROFILE

### Ce qu'on a testé
- session-ticket sans params / avec params / avec protocol=1
- resolve-profile sans params / avec params / avec protocol=1
- SO_PEERCRED (pid, uid, gid)

### Résultat
| Test | Statut | Détail |
|------|--------|--------|
| session-ticket (sans params) | ❌ PermissionError | invalid bootstrap envelope |
| session-ticket (avec params) | ❌ PermissionError | invalid bootstrap envelope |
| session-ticket (protocol=1) | ❌ PermissionError | stale runtime instance |
| resolve-profile (sans params) | ❌ PermissionError | invalid resolve envelope |
| resolve-profile (avec params) | ❌ PermissionError | invalid resolve envelope |
| resolve-profile (protocol=1) | ❌ PermissionError | invalid resolve parameters |

### À quoi ça sert
- **session-ticket**: Mint un ticket bootstrap runtime (accès aux sessions)
- **resolve-profile**: Résout un profil vers son instance runtime
- **Protection**: peer_subject (SO_PEERCRED) + instance_id + protocol=1
- **Non contournable** sans modifier le code source Hermes

### Verdict: 🟢 PORTE PROTÉGÉE
Protection native Hermes robuste. peer_subject requis. Non exploitable sans code source.

---

## ÉTAPE 4 — NETTOYAGE SOCKETS RPC

### Ce qu'on a testé
- Listage 11 sockets RPC dans /tmp
- Test connexion sur chaque socket
- Identification actif vs orphelin
- Suppression des orphelins

### Résultat
| Métrique | Avant | Après |
|----------|-------|-------|
| Sockets RPC | 11 | 1 |
| Actifs | 1 | 1 |
| Orphelins | 10 | 0 |
| Nettoyés | — | 10 |

### À quoi ça sert
- **Sockets RPC**: Communication inter-processus Hermes (kernel, gateway, agent)
- **Actif**: `/tmp/hermes_rpc_b7f7235a4ba9400d9bbfa0bd7fcdedaa.sock` (token 43 chars)
- **Orphelins**: 10 sockets morts (processus terminés, sockets non nettoyés)
- **Risque**: Un attaquant pourrait se connecter à un socket orphelin et injecter des commandes

### Verdict: 🟢 NETTOYÉ
10 orphelins supprimés. 1 actif conservé avec token. Surface d'attaque réduite.

---

## ÉTAPE 5 — CARTOGRAPHIE ANDROID SOCKETS

### Ce qu'on a testé
- Listage 59 sockets dans /dev/socket
- Classement par catégorie
- Vérification permissions
- Test connexion échantillon

### Résultat
| Catégorie | Nombre | Exemples |
|-----------|--------|----------|
| Radio/Tel | 4 | qcrild, qmux_radio, ims_datad |
| Audio | 1 | audioserver (0o775) |
| Thermal | 4 | thermal-send/recv |
| Log/Debug | 8 | logd, logdr, tombstoned |
| System | 4 | zygote, lmkd, property_service |
| WiFi/BT | 3 | wigig (0o770), wpa_wlan0 |
| DNS/Net | 2 | dnsproxyd, mdns |
| Camera | 2 | qvrservice_vndr |
| Health | 1 | nubiahealthd |
| Other | 30 | adpl_cmd, fwmarkd, location... |

### Permissions
- **World-accessible**: 1 (audioserver 0o775)
- **Restreints**: 1 (wigig 0o770)
- **Non testés**: 57 (permission denied ou absents du namespace)

### À quoi ça sert
- **59 sockets Android** = surface d'attaque locale
- **audioserver** (0o775) = world-accessible, potentiellement exploitable
- **wigig** (0o770) = WiGig (60GHz WiFi), restreint
- **qcrild** = radio LTE/5G, pourrait permettre interception cellulaire
- **dnsproxyd** = proxy DNS, pourrait permettre sniffing DNS
- **logd** = logging système, pourrait exposer des données sensibles

### Verdict: 🔵 SURFACE D'ATTAQUE LOCALE
59 sockets Android présents. 1 world-accessible (audioserver). 57 non testés (permission denied). Nécessite privilèges root pour exploitation.

---

## SYNTHÈSE GLOBALE

### Portes par statut

| Statut | Nombre | Portes |
|--------|--------|--------|
| 🔴 CRITIQUE (exploitable) | 2 | gateway.sock (11 verbes), migrate-profile-identity |
| 🟡 ACTIVE (vide) | 1 | relay-link (0 plateformes) |
| 🟢 PROTÉGÉE | 2 | session-ticket, resolve-profile |
| 🔴 WAF | 1 | OAuth inference API (Cloudflare) |
| 🟢 NETTOYÉE | 10 | sockets RPC orphelins supprimés |
| 🔵 LOCAL (root requis) | 59 | sockets Android |

### Ce que chaque accès donne

| Accès | Donne | Exploitable? |
|-------|-------|-------------|
| gateway.sock status | PID, argv, hermes_home | ✅ Info |
| gateway.sock identify | profile, code_sha | ✅ Info |
| gateway.sock active-work | Sessions, tool, PID | ✅ Surveillance |
| gateway.sock reload-plugins | 62 plugins, injection | ✅ Injection code |
| gateway.sock pause-for-update | Gèle gateway | ✅ DoS |
| gateway.sock migrate-profile-identity | Réécrit DB | ✅ Modification données |
| gateway.sock purge-profile-identity | Supprime identité | ✅ Destruction |
| gateway.sock serve-profile | Expose profil | ⚠️ Multiplexer non prêt |
| gateway.sock relay-link | Mint codes externes | ⚠️ 0 plateformes |
| session-ticket | Ticket runtime | ❌ peer_subject requis |
| resolve-profile | Résolution profil | ❌ peer_subject requis |
| OAuth inference | LLM direct | ❌ Cloudflare WAF |
| RPC socket | IPC kernel | ❌ Token requis |
| Android sockets | Système Android | ❌ Root requis |

### Recommandations prioritaires

1. **Immédiat**: Router tous les accès ZOR via le pont chiffré (secure_bridge.py)
2. **Immédiat**: Désactiver `reload-plugins` et `pause-for-update` (si possible via config)
3. **Court terme**: Ajouter token d'auth sur gateway.sock (modifier code source)
4. **Court terme**: Restreindre `migrate-profile-identity` et `purge-profile-identity`
5. **Moyen terme**: Auditer `audioserver` (0o775 world-accessible)
6. **Moyen terme**: Tester les 57 sockets Android non testés (root requis)

### Fichiers
- Rapport détaillé: `cable/cartographie_complete.md`
- Scripts: `cable/access_audit.py`, `cable/secure_bridge.py`, `cable/account_security.py`
- Backups: `cable/backups/` (18 fichiers)