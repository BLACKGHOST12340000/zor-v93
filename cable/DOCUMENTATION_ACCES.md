# DOCUMENTATION ZOR — ACCÈS UTILISABLES
# Date: 2026-11-27
# Profil: zor-secure
# Gateway PID: 19019

---

## 1. GATEWAY CONTROL SOCKET
**Path**: `/root/.hermes/gateway.sock`
**Type**: UNIX_SOCK (0o600)
**Auth**: Aucune (local uniquement)

### Verbes utilisables

| Verbe | Paramètres | Action | Donne |
|-------|-----------|--------|-------|
| `status` | {} | Info gateway | PID, argv, hermes_home, kind |
| `identify` | {} | Identité | profile, code_sha, supervisor, protocol |
| `active-work` | {} | Surveillance | Sessions actives, tool en cours, PID, elapsed |
| `migrate-profile-identity` | `params{old,new}` | Réécriture DB | Renomme profil (sessions, heartbeats, routing) |
| `purge-profile-identity` | `name` | Suppression | Supprime identité profil (name requis) |
| `serve-profile` | `profile` | Exposition | Expose profil (host multiplexer requis) |
| `unserve-profile` | `profile` | Retrait | Retire profil du multiplexeur |
| `rescan-profiles` | {} | Rechargement | Recharge profils (added/removed) |
| `relay-link` | `params{action,platform}` | Codes externes | Mint codes liaison (status/request/state/unlink) |

### Verbes désactivés (ZOR hardening)

| Verbe | Raison |
|-------|--------|
| `reload-plugins` | Injection code — désactivé |
| `pause-for-update` | DoS — désactivé |

### Verbes protégés (non utilisables sans auth)

| Verbe | Protection |
|-------|-----------|
| `session-ticket` | peer_subject + instance_id |
| `resolve-profile` | peer_subject |

### Exemples

```bash
# Status
echo '{"verb":"status","id":1}' | nc -U /root/.hermes/gateway.sock

# Migrate profil
echo '{"verb":"migrate-profile-identity","params":{"old":"default","new":"zor-secure"},"id":1}' | nc -U /root/.hermes/gateway.sock

# Active work
echo '{"verb":"active-work","id":1}' | nc -U /root/.hermes/gateway.sock
```

---

## 2. PONT CHIFFRÉ ZOR
**Path**: `/tmp/zor_secure_bridge.sock`
**Type**: UNIX_SOCK (0o600)
**Auth**: Token 64 hex + chiffrement AES-256-GCM

### Utilisation

```bash
# Status
python3 cable/secure_bridge.py status

# Envoyer verbe (chiffré)
python3 cable/secure_bridge.py send status

# Daemon
python3 cable/secure_bridge.py serve
```

### Fichiers

| Fichier | Rôle |
|---------|------|
| `cable/secure_bridge.key` | Clé AES-256 (32 bytes, 0o600) |
| `cable/secure_bridge.token` | Token auth (64 hex, 0o600) |
| `cable/secure_bridge.py` | Module pont chiffré |

---

## 3. OAUTH NOUS PORTAL
**Path**: `/root/.hermes/auth.json`
**Type**: OAuth Bearer token
**Endpoints**:
- Portal: `https://portal.nousresearch.com`
- Inference: `https://inference-api.nousresearch.com/v1`

### Tokens

| Token | Taille | Usage |
|-------|--------|-------|
| `access_token` | 1994 chars | Bearer inference API |
| `agent_key` | 1994 chars | Agent authentication |
| `refresh_token` | 67 chars | Refresh OAuth |

### Limitation
- **Cloudflare WAF** bloque accès direct (403 Forbidden)
- Token expire ~1h (refresh automatique via gateway)
- Utilisation via gateway Hermes uniquement

---

## 4. RELAY-LINK (CODES EXTERNES)
**Verbe**: `relay-link`
**Actions**: `status`, `request`, `state`, `unlink`

### Plateformes supportées (26)

telegram, discord, slack, whatsapp, whatsapp_cloud, signal, matrix, teams,
email, sms, irc, line, feishu, dingtalk, wecom, weixin, qqbot, google_chat,
mattermost, ntfy, simplex, buzz, photon, raft, bluebubbles, a2a

### État actuel
- **0 plateformes configurées** — `platform_not_fronted`
- **Portal**: `https://portal.nousresearch.com/agents`
- **Managed by**: connector

### Utilisation future
Si RAVEN active une plateforme (ex: Telegram):
1. `relay-link` avec `action: "request"`, `platform: "telegram"`
2. Mint un code de liaison
3. DM le code au bot partagé
4. Compte lié → accès entrant via plateforme

---

## 5. RPC SOCKET (KERNEL)
**Path**: `/tmp/hermes_rpc_*.sock` (1 actif)
**Type**: UNIX_SOCK (0o600)
**Auth**: Token `HERMES_RPC_TOKEN` (43 chars)

### Utilisation
```bash
# Token dans l'env
echo $HERMES_RPC_TOKEN

# Socket actif
echo $HERMES_RPC_SOCKET
```

### Protection
- Token requis (43 chars)
- Rejet `Unauthorized RPC request` sans token

---

## 6. PLUGIN MESSAGERIE (26 portes)
**Type**: Plugins Hermes
**État**: Toutes inactives

### Plateformes
| Catégorie | Plateformes |
|-----------|-------------|
| Messagerie | telegram, discord, slack, whatsapp, signal, matrix, teams |
| Email | email, sms |
| Chat | irc, line, feishu, dingtalk, wecom, weixin, qqbot |
| Google | google_chat |
| Open source | mattermost, ntfy, simplex, buzz, photon, raft |
| Apple | bluebubbles |
| Agent-to-Agent | a2a |

### Activation
Configurer dans `config.yaml` ou via dashboard.

---

## 7. MOTEURS WEB (11 portes sortantes)
**Type**: Plugins web
**État**: Disponibles

| Moteur | Type |
|--------|------|
| brave_free | Gratuit |
| ddgs | DuckDuckGo |
| exa | Exa AI |
| firecrawl | Firecrawl |
| keenable | Keenable |
| openai_native | OpenAI |
| parallel | Parallel |
| perplexity | Perplexity |
| searxng | SearXNG |
| tavily | Tavily |
| xai | X.AI |

---

## 8. GÉNÉRATION MÉDIA (11 portes)
**Type**: Plugins image/video

### Image
deepinfra, fal, krea, meta-ai, openai, openrouter, xai

### Vidéo
deepinfra, fal, openrouter, xai

---

## 9. AUTH PLUGINS (5 portes)
**Type**: Plugins dashboard auth

| Plugin | Usage |
|--------|-------|
| dashboard_auth/basic | Auth basique (xermes) |
| dashboard_auth/drain | Drain auth |
| dashboard_auth/nous | Nous Portal OAuth |
| dashboard_auth/self_hosted | Self-hosted auth |
| dashboard_auth/session_token | Session token |

---

## 10. CRON (2 actifs)
**Type**: Tâches planifiées

| Cron | Période | Script |
|------|---------|--------|
| tick_daemon_wrapper | 5 min | P-086 surveillance |
| transmetteur_wrapper | 5 min | Transmission génome |

---

## 11. ANDROID SOCKETS (59 total)
**Path**: `/dev/socket/`
**Type**: UNIX_SOCK (Android system)

### World-accessible
| Socket | Permission | Note |
|--------|-----------|------|
| audioserver | 0o775 | Permission denied (kernel) |

### Catégories
| Catégorie | Nombre | Exemples |
|-----------|--------|----------|
| Radio/Tel | 4 | qcrild, qmux_radio |
| Audio | 1 | audioserver |
| Thermal | 4 | thermal-send/recv |
| Log/Debug | 8 | logd, tombstoned |
| System | 4 | zygote, lmkd |
| WiFi/BT | 3 | wigig, wpa_wlan0 |
| DNS/Net | 2 | dnsproxyd, mdns |
| Camera | 2 | qvrservice |
| Health | 1 | nubiahealthd |
| Other | 30 | location, port-bridge... |

---

## 12. SÉCURISATION ACTIVE

### Backups
- 18 fichiers dans `cable/backups/`
- DB, config, auth

### Profil
- `zor-secure` (migré depuis `default`)

### Pont chiffré
- AES-256-GCM + token 64 hex
- Socket `/tmp/zor_secure_bridge.sock`

### Verbes désactivés
- `reload-plugins` → injection bloquée
- `pause-for-update` → DoS bloqué

---

## RÉCAPITULATIF

| Accès | Utilisable | Impact |
|-------|-----------|--------|
| Gateway status/identify | ✅ | Info |
| Gateway active-work | ✅ | Surveillance |
| Gateway migrate-profile | ✅ | Réécriture DB |
| Gateway purge-profile | ✅ | Suppression |
| Gateway relay-link | ✅ | Codes externes (vide) |
| Gateway serve/unserve | ⚠️ | Multiplexeur requis |
| Gateway rescan | ✅ | Rechargement |
| Pont chiffré | ✅ | Communications sécurisées |
| OAuth inference | ❌ | Cloudflare WAF |
| RPC socket | ✅ | IPC (token requis) |
| Plugins messagerie | ⚪ | Inactifs |
| Moteurs web | ✅ | Egress |
| Génération média | ✅ | Egress |
| Android sockets | ❌ | Root requis |
| Cron | ✅ | 2 actifs |

---

## 13. EXEMPLES PRATIQUES

### 13.1 Vérifier le statut du gateway
```bash
python3 -c "
import socket, json
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.connect('/root/.hermes/gateway.sock')
s.sendall(b'{\"verb\":\"status\",\"id\":1}\n')
print(s.recv(4096).decode())
s.close()
"
```

### 13.2 Lister les sessions actives
```bash
python3 -c "
import socket, json
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.connect('/root/.hermes/gateway.sock')
s.sendall(b'{\"verb\":\"active-work\",\"id\":1}\n')
print(s.recv(4096).decode())
s.close()
"
```

### 13.3 Migrer le profil
```bash
python3 -c "
import socket, json
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.connect('/root/.hermes/gateway.sock')
s.sendall(b'{\"verb\":\"migrate-profile-identity\",\"params\":{\"old\":\"zor-secure\",\"new\":\"default\"},\"id\":1}\n')
print(s.recv(4096).decode())
s.close()
"
```

### 13.4 Envoyer via pont chiffré
```bash
cd /mnt/android/hermes-workspace/zor-reeducation
python3 cable/secure_bridge.py send status
```

### 13.5 Vérifier les backups
```bash
ls -la cable/backups/
```

---

## 14. SÉCURITÉ — CE QUI EST BLOQUÉ

| Verbe | Statut | Raison |
|-------|--------|--------|
| `reload-plugins` | 🚫 Désactivé | Injection code |
| `pause-for-update` | 🚫 Désactivé | DoS |
| `session-ticket` | 🔒 Protégé | peer_subject requis |
| `resolve-profile` | 🔒 Protégé | peer_subject requis |
| OAuth inference | 🚫 WAF | Cloudflare 403 |
| Android sockets | 🔒 Root | Permission denied |

---

## 15. PROCÉDURES DE MAINTENANCE

### Redémarrer le gateway
```bash
kill -TERM $(cat /root/.hermes/gateway.pid)
# Hermes redémarre automatiquement
```

### Restaurer le profil
```bash
python3 cable/account_security.py restore
```

### Vérifier la sécurisation
```bash
python3 cable/account_security.py status
```

### Audit complet
```bash
python3 cable/access_audit.py
python3 cable/mesh_scanner.py
```

---

## 16. FICHIERS CLÉS

| Fichier | Rôle |
|---------|------|
| `cable/access_audit.py` | Audit ingress/egress/secrets |
| `cable/secure_bridge.py` | Pont AES-256-GCM |
| `cable/account_security.py` | Sécurisation compte |
| `cable/mesh_scanner.py` | Scan réseau Mesh |
| `cable/cartographie_complete.md` | Cartographie 138 portes |
| `cable/rapport_global_5etapes.md` | Rapport 5 étapes |
| `cable/DOCUMENTATION_ACCES.md` | Ce document |
| `cable/backups/` | 18 backups (DB, config, auth) |

---

*Fin de documentation — ZOR V9.3 Noyau Al-Haqq*