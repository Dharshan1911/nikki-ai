# Nexus AI — API Design

Base URL: `/api/v1`  
OpenAPI: `/docs` (development)

## Authentication

Local-first default: API key header `X-API-Key` (optional, configured via `NEXUS_API_KEY`). Extend with OAuth2 as needed.

---

## Orchestrator

| Method | Path | Description |
|--------|------|-------------|
| POST | `/orchestrator/run` | Submit user intent; returns `task_id` |
| GET | `/orchestrator/tasks/{task_id}` | Task status and results |
| GET | `/orchestrator/tasks` | List tasks (paginated) |

**POST /orchestrator/run**

```json
{
  "message": "Compare flask vs fastapi for a new API",
  "conversation_id": "uuid-optional",
  "preferred_agent": "github_research"
}
```

---

## Conversations

| Method | Path | Description |
|--------|------|-------------|
| GET | `/conversations` | List conversations |
| GET | `/conversations/{id}` | Conversation with messages |
| POST | `/conversations` | Create conversation |
| DELETE | `/conversations/{id}` | Delete conversation |

---

## Voice

| Method | Path | Description |
|--------|------|-------------|
| POST | `/voice/transcribe` | Upload audio → text |
| POST | `/voice/synthesize` | Text → audio (base64 WAV) |
| POST | `/voice/wake/check` | Audio chunk wake-word detection |
| WS | `/voice/stream` | Continuous voice session |

---

## Linux

| Method | Path | Description |
|--------|------|-------------|
| GET | `/linux/files` | List directory (`path` query) |
| POST | `/linux/files/read` | Read file content |
| POST | `/linux/files/write` | Write file (approval if outside workspace) |
| POST | `/linux/apps/launch` | Launch application |
| POST | `/linux/terminal/exec` | Execute command (approval for risky) |
| GET | `/linux/system/metrics` | CPU, memory, disk, load |

---

## Raspberry Pi

| Method | Path | Description |
|--------|------|-------------|
| GET | `/pi/hosts` | Registered Pi hosts |
| POST | `/pi/hosts` | Add host (SSH config) |
| POST | `/pi/hosts/{id}/exec` | Remote command |
| POST | `/pi/hosts/{id}/deploy` | Deploy files via SFTP |
| GET | `/pi/hosts/{id}/services` | systemd service status |
| POST | `/pi/hosts/{id}/sensors/read` | Read sensor (GPIO/I2C config) |

---

## GitHub Research

| Method | Path | Description |
|--------|------|-------------|
| POST | `/github/search` | Search repositories |
| POST | `/github/compare` | Compare N repositories |
| GET | `/github/recommendations/{query_id}` | Best repo recommendation |

---

## Project Builder

| Method | Path | Description |
|--------|------|-------------|
| POST | `/builder/analyze` | Analyze request → architecture plan |
| POST | `/builder/generate` | Generate code scaffold |
| POST | `/builder/install-deps` | Install dependencies |
| POST | `/builder/docs` | Generate documentation |

---

## Security

| Method | Path | Description |
|--------|------|-------------|
| GET | `/security/approvals` | Pending approvals |
| POST | `/security/approvals/{id}/approve` | Approve action |
| POST | `/security/approvals/{id}/deny` | Deny action |
| GET | `/security/audit` | Audit log (filtered, paginated) |
| GET | `/security/secrets` | List secret keys (not values) |
| POST | `/security/secrets` | Store encrypted secret |
| POST | `/security/sandbox/run` | Execute code in sandbox |

---

## WebSocket Events

`WS /api/v1/ws/events?conversation_id=...`

```json
{"type": "task_progress", "task_id": "...", "agent": "linux", "status": "running"}
{"type": "approval_required", "approval_id": "...", "summary": "rm -rf detected"}
{"type": "agent_message", "agent": "voice", "content": "..."}
```

---

## Error Format

```json
{
  "detail": "Human-readable message",
  "code": "APPROVAL_REQUIRED",
  "approval_id": "uuid"
}
```

HTTP status: `202` when approval pending, `403` denied, `422` validation.
