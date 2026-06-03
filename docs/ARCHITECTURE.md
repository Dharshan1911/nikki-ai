# Nexus AI — System Architecture

## Overview

Nexus AI is a **local-first**, modular autonomous engineering platform. A central **Orchestrator** routes user intents to specialized **agents** over an internal **message bus**. All side effects pass through a **Security Layer** (approval queue, audit log, sandbox).

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         React Dashboard (Vite)                          │
│  Voice │ Linux │ Pi │ GitHub │ Builder │ Security │ Audit │ Conversations │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ REST / WebSocket
┌───────────────────────────────▼─────────────────────────────────────────┐
│                         FastAPI Application                              │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────────────────────────┐ │
│  │ API v1      │  │ DI Container │  │ WebSocket (voice stream, events) │ │
│  └──────┬──────┘  └──────┬───────┘  └─────────────────────────────────┘ │
│         │                │                                               │
│  ┌──────▼────────────────▼──────────────────────────────────────────┐ │
│  │                    Agent Orchestrator                                 │ │
│  │  intent classification → agent selection → task lifecycle             │ │
│  └──────┬───────────┬───────────┬───────────┬───────────┬──────────────┘ │
│         │           │           │           │           │                 │
│  ┌──────▼──┐ ┌──────▼──┐ ┌─────▼────┐ ┌────▼────┐ ┌────▼────┐ ┌───────▼──┐
│  │ Voice   │ │ Linux   │ │ RPi      │ │ GitHub  │ │ Builder │ │ Security │ │
│  │ Agent   │ │ Agent   │ │ Agent    │ │ Agent   │ │ Agent   │ │ Service  │ │
│  └────┬────┘ └────┬────┘ └────┬─────┘ └────┬────┘ └────┬────┘ └────┬─────┘
│       │           │           │            │           │           │       │
│  ┌────▼───────────▼───────────▼────────────▼───────────▼───────────▼─────┐ │
│  │                        Service Layer (SOLID interfaces)                 │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        ▼                       ▼                       ▼
   PostgreSQL              Redis (bus)      Sandbox Service (HTTP)
                                                      │
                                              Docker (isolated)
```

## Folder Structure

```
nexus-ai/
├── docker-compose.yml
├── .env.example
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API.md
│   └── AGENT_FLOW.md
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/
│   └── app/
│       ├── main.py
│       ├── container.py              # Dependency injection wiring
│       ├── core/                     # Config, security, deps, logging
│       ├── db/                       # SQLAlchemy models, session
│       ├── schemas/                  # Pydantic DTOs
│       ├── api/v1/                   # HTTP routers
│       ├── agents/                   # Multi-agent framework
│       └── services/                 # Domain services per feature
├── frontend/
│   └── src/
│       ├── api/                      # Typed HTTP client
│       ├── components/               # UI building blocks
│       ├── pages/                    # Route-level views
│       ├── hooks/                    # React hooks
│       └── types/                    # Shared TS types
├── sandbox/                          # Untrusted code runtime image
└── sandbox-service/                  # Microservice with Docker socket access
```

## Design Principles

| Principle | Implementation |
|-----------|----------------|
| **SOLID** | `Protocol` interfaces in `services/*/interfaces.py`; agents depend on abstractions |
| **DI** | `container.py` builds singletons; FastAPI `Depends()` resolves per-request services |
| **Modular** | Each agent + service is independently testable |
| **Local-first** | Ollama/Whisper/Piper defaults; cloud keys optional |
| **Security by default** | `ActionRisk` enum gates dangerous operations |

## Agent Communication

1. User message → `POST /api/v1/orchestrator/run` or WebSocket voice pipeline
2. Orchestrator creates `AgentTask` (persisted)
3. Intent router selects agent(s); may chain (e.g. GitHub → Builder)
4. Agent publishes `AgentMessage` on bus (`Redis` or `InMemoryMessageBus`)
5. Security service intercepts `ActionRequest` with `risk >= HIGH`
6. On approval, agent completes; results stored in `task_results` + conversation memory

See [AGENT_FLOW.md](./AGENT_FLOW.md) for sequence diagrams.

## Database

PostgreSQL stores conversations, tasks, approvals, audit events, Pi hosts, secrets metadata, and GitHub research cache. See `backend/app/db/models/` and Alembic migration `001_initial`.

## Deployment

- **backend**: Uvicorn, multi-worker in production via gunicorn (optional)
- **frontend**: Nginx serving static Vite build
- **sandbox-service**: On-demand `docker run` for untrusted code (backend calls via HTTP + API key; only this service mounts `docker.sock`)
- **postgres / redis**: Health-checked dependencies in Compose

## Extension Points

- Add agent: subclass `BaseAgent`, register in `AgentRegistry`
- Add STT/TTS: implement `SpeechToTextProvider` / `TextToSpeechProvider`
- Add LLM: implement `LLMProvider` in `services/llm/`
