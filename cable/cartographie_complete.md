# ZOR CARTOGRAPHIE COMPLÈTE — TOUTES LES PORTES
# Date: 2026-11-27
# Profil: zor-secure

## 1. GATEWAY CONTROL SOCKET (11 verbes non authentifiés)

| Verbe | Paramètres | Donne | Risque |
|-------|-----------|-------|--------|
| status | {} | PID, argv, hermes_home | INFO |
| identify | {} | profile, code_sha, supervisor | INFO |
| active-work | {} | Sessions actives, tool en cours, PID | SURVEILLANCE |
| reload-plugins | {} | 62 plugins listés, injection code | HAUT |
| pause-for-update | {} | Gèle gateway (DoS) | HAUT |
| purge-profile-identity | name | Supprime identité (name requis) | CRITIQUE |
| migrate-profile-identity | params{old,new} | Réécrit DB (70 sessions, 82 heartbeats) | CRITIQUE |
| serve-profile | profile | Expose profil (host multiplexer) | MOYEN |
| unserve-profile | profile | Retire profil | MOYEN |
| rescan-profiles | {} | Recharge profils | INFO |
| relay-link | params{action} | Mint codes externes (status/request/state/unlink) | HAUT |

## 2. VERBES PROTÉGÉS (peer_subject requis)

| Verbe | Protection | Donne |
|-------|-----------|-------|
| session-ticket | peer_subject + params | Ticket bootstrap runtime |
| resolve-profile | peer_subject | Résolution profil |

## 3. OAUTH NOUS PORTAL (porte maîtresse)

| Element | Valeur |
|---------|--------|
| portal_base_url | https://portal.nousresearch.com |
| inference_base_url | https://inference-api.nousresearch.com/v1 |
| access_token | 1994 chars (Bearer) |
| agent_key | 1994 chars |
| refresh_token | 67 chars |
| scope | inference:invoke |
| auth_method | oauth_device_code |
| expires_at | 2026-11-27T17:00:17 UTC |
| TLS | 1.3, AES-256-GCM |

## 4. PLUGIN MESSAGERIE (26 portes entrantes, toutes inactives)

telegram, discord, slack, whatsapp, whatsapp_cloud, signal, matrix, teams,
email, sms, irc, line, feishu, dingtalk, wecom, weixin, qqbot, google_chat,
mattermost, ntfy, simplex, buzz, photon, raft, bluebubbles, a2a

## 5. MOTEURS WEB (11 portes sortantes)

brave_free, ddgs, exa, firecrawl, keenable, openai_native, parallel,
perplexity, searxng, tavily, xai

## 6. GÉNÉRATION MÉDIA (11 portes)

image_gen: deepinfra, fal, krea, meta-ai, openai, openrouter, xai
video_gen: deepinfra, fal, openrouter, xai

## 7. AUTH PLUGINS (5 portes)

dashboard_auth: basic, drain, nous, self_hosted, session_token

## 8. SOCKETS RPC (10 dans /tmp, 1 actif)

- /tmp/hermes_rpc_*.sock (10 sockets, 0o600)
- Token: HERMES_RPC_TOKEN (43 chars)
- État: 1 actif, 9 orphelins

## 9. CRON (2 actifs)

- tick_daemon_wrapper.py (P-086, 5min)
- transmetteur_wrapper.py (5min)

## 10. ANDROID SOCKETS (50+ dans /dev/socket)

- wigig (0o770) — permission denied
- audioserver (0o775) — permission denied
- 50+ autres (lmkd, logd, zygote, etc.) — non testés

## 11. FICHIERS SENSIBLES

| Fichier | Taille | Mode |
|---------|--------|------|
| .env | 28472b | 0o600 |
| auth.json | 10300b | 0o600 |
| config.yaml | 980b | 0o600 |

## 12. PONT CHIFFRÉ (ZOR)

- Socket: /tmp/zor_secure_bridge.sock (0o600)
- Chiffrement: AES-256-GCM
- Token: 64 hex
- Clé: 32 bytes

## TOTAL PORTES CARTOGRAPHIÉES: 62 plugins + 11 verbes + 2 protégés + 1 OAuth + 10 RPC + 2 cron + 50 Android = 138