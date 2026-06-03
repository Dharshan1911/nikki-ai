# Nexus AI

Production-ready, **local-first** autonomous engineering assistant for Linux and Raspberry Pi environments.

## Stack

| Layer | Technology |
|-------|------------|
| API | FastAPI, async SQLAlchemy, Alembic |
| UI | React 18, TypeScript, Vite |
| Data | PostgreSQL 16 |
| Messaging | Redis (optional in-memory fallback) |
| Deploy | Docker Compose |

## Quick Start

```bash
cp .env.example .env
docker compose up --build -d
```

- **API**: http://localhost:8000/docs
- **Dashboard**: http://localhost:3000

Run migrations inside the backend container:

```bash
docker compose exec backend alembic upgrade head
```

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/API.md](docs/API.md), and [docs/AGENT_FLOW.md](docs/AGENT_FLOW.md).

## Modules

1. **Voice** — wake word, STT/TTS, conversation memory
2. **Linux** — files, apps, terminal, system metrics
3. **Raspberry Pi** — SSH, deploy, services, sensors
4. **GitHub Research** — search, compare, maintenance scoring
5. **Project Builder** — architecture, codegen, deps, docs
6. **Security** — approvals, audit log, isolated sandbox service, secrets vault

## Development (without Docker)

```bash
# Backend
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload

# Frontend
cd frontend && npm install && npm run dev
```

## License

MIT
