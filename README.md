# AI OS — Ayyappa

Event-driven AI Operating System. Receives triggers via webhooks or schedules, processes them asynchronously, and responds via a multi-agent hierarchy.

## Stack

- FastAPI + Uvicorn (API)
- Celery + Redis (async task queue)
- PostgreSQL + Alembic (persistence + migrations)
- Caddy (reverse proxy)
- Anthropic Claude / HuggingFace (LLM)
- Docker Compose (orchestration)

## Local Dev (WSL + Pipenv)

```bash
# Prerequisites: WSL2 (Ubuntu), Python 3.11, Docker Desktop with WSL integration
pipenv install
cp .env.example .env
# Fill in your keys in .env
```

## Run

```bash
docker compose up -d --build
```

- API via Caddy: `http://localhost/health`
- Direct API: `http://localhost:8000/health`
- Detailed health: `http://localhost:8000/health/detailed`
- WebSocket agent: `ws://localhost:8000/ws/agent`
- Agent memories: `http://localhost:8000/memories`

## Webhooks

### WhatsApp
- Verify: `GET /webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=...&hub.challenge=...`
- Inbound: `POST /webhooks/whatsapp` with `X-Hub-Signature-256: sha256=<hex>`

### Telegram
- Set webhook: `https://api.telegram.org/bot<token>/setWebhook?url=https://<host>/webhooks/telegram`
- Inbound: `POST /webhooks/telegram` with optional `X-Telegram-Bot-Api-Secret-Token`

### Slack
- Events API URL: `https://<host>/webhooks/slack`
- Inbound: `POST /webhooks/slack` with `X-Slack-Signature`

## Agent Features (inspired by Agent Zero)

- Multi-turn reasoning with reflection loop
- Persistent long-term memory (DB-backed)
- Built-in tools: save_idea, save_memory, recall_memory, read_context, write_context
- Context hub (filesystem knowledge store with optional Git sync)
- WebSocket endpoint for real-time interaction

## Migrations

```bash
# Inside container or WSL with DATABASE_URL set:
alembic upgrade head

# Generate a new migration after model changes:
alembic revision --autogenerate -m "description"
```
