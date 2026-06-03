# Database Schema

PostgreSQL 16 — managed via Alembic (`backend/alembic/versions/001_initial_schema.py`).

## Entity Relationship

```
conversations 1──* messages
conversations 1──* agent_tasks (nullable FK)
approval_requests (optional task_id)
pi_hosts (standalone)
secret_vault (standalone)
github_research_cache (standalone)
audit_logs (standalone)
```

## Tables

### conversations
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| title | varchar(255) | |
| channel | varchar(32) | `text` \| `voice` |
| metadata | JSONB | optional |
| created_at, updated_at | timestamptz | |

### messages
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| conversation_id | UUID FK → conversations | CASCADE |
| role | varchar(32) | user \| assistant \| system |
| content | text | |
| agent_name | varchar(64) | nullable |
| metadata | JSONB | |
| created_at | timestamptz | |

### agent_tasks
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| conversation_id | UUID FK | SET NULL |
| agent_name | varchar(64) | |
| status | varchar(32) | pending, running, awaiting_approval, completed, failed |
| input_message | text | |
| result | JSONB | |
| error | text | |
| metadata | JSONB | |
| created_at, completed_at | timestamptz | |

### approval_requests
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| task_id | UUID | nullable |
| action_type | varchar(64) | |
| risk_level | varchar(16) | LOW–CRITICAL |
| summary | text | |
| payload | JSONB | |
| status | varchar(16) | pending \| approved \| denied |
| resolved_at, created_at | timestamptz | |

### audit_logs
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| actor | varchar(64) | |
| action_type | varchar(64) | |
| resource | varchar(512) | |
| outcome | varchar(32) | success \| denied \| pending \| approved |
| details | JSONB | |
| ip_address | varchar(45) | |
| created_at | timestamptz | |

### pi_hosts
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| name, host | varchar | |
| port | int | default 22 |
| username | varchar(64) | |
| ssh_key_secret_name | varchar(128) | references secret_vault.name |
| tags | JSONB | |
| last_seen_at, created_at | timestamptz | |

### secret_vault
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| name | varchar(128) UNIQUE | |
| encrypted_value | text | Fernet encrypted |
| description | varchar(512) | |
| created_at, updated_at | timestamptz | |

### github_research_cache
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | query_id for API |
| query_hash | varchar(64) UNIQUE | SHA256 prefix |
| query | varchar(512) | |
| results | JSONB | scored repositories |
| recommendation | JSONB | best repo |
| created_at, expires_at | timestamptz | |
