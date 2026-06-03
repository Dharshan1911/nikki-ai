# Agent Communication Flow

## Message Bus

Agents communicate asynchronously via `AgentMessage`:

```python
@dataclass
class AgentMessage:
    id: str
    source: str          # agent name
    target: str | None   # None = broadcast
    task_id: str
    type: MessageType    # request | response | event | error
    payload: dict
    timestamp: datetime
```

**Redis mode** (`USE_REDIS_BUS=true`): pub/sub channel `nexus:agent:{task_id}`  
**Local mode**: `InMemoryMessageBus` for single-node dev

## Sequence: User Request → Multi-Agent

```mermaid
sequenceDiagram
    participant U as User / Dashboard
    participant API as FastAPI
    participant O as Orchestrator
    participant S as SecurityService
    participant G as GitHubAgent
    participant B as ProjectBuilderAgent
    participant DB as PostgreSQL

    U->>API: POST /orchestrator/run
    API->>O: run(message, conversation_id)
    O->>DB: create AgentTask (pending)
    O->>O: classify_intent()
    alt github research
        O->>G: execute(task)
        G->>S: check_action(search_api)
        S-->>G: allowed
        G->>G: search + score repos
        G->>DB: store results
    else build project
        O->>G: execute (optional research)
        G-->>O: recommendation
        O->>B: execute(task, context)
        B->>S: check_action(write_files)
        alt high risk
            S->>DB: create ApprovalRequest
            S-->>API: approval_required event
            API-->>U: 202 + approval_id
            U->>API: POST approve
            API->>S: approve(id)
            S->>B: resume
        end
        B->>B: generate + sandbox test
        B->>DB: task complete
    end
    O->>DB: update task status
    API-->>U: task result + messages
```

## Intent Classification

The orchestrator uses keyword + LLM hybrid routing:

| Intent | Primary Agent | May Chain |
|--------|---------------|-----------|
| voice / speak | VoiceAgent | — |
| file / terminal / system | LinuxAgent | Security |
| pi / ssh / deploy / sensor | RaspberryPiAgent | Security |
| github / repo / compare | GitHubResearchAgent | — |
| build / create project / scaffold | ProjectBuilderAgent | GitHubResearch |
| unknown | Orchestrator (LLM fallback) | any |

## Security Intercept

Every `ActionRequest` includes:

- `action_type`: enum (file_write, terminal_exec, ssh_exec, sandbox_run, ...)
- `risk`: LOW | MEDIUM | HIGH | CRITICAL
- `payload`: sanitized description for audit

`CRITICAL` always requires approval. `HIGH` when `REQUIRE_APPROVAL_FOR_DANGEROUS=true`.

## Conversation Memory

Voice and text share `Conversation` + `Message` tables. Agents receive last N messages as context in `AgentContext.memory`.

## Task Lifecycle

```
pending → running → awaiting_approval → running → completed
                  ↘ failed
                  ↘ cancelled
```
