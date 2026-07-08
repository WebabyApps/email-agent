# AI Office Mail Agent

Multi-tenant AI mail agent for small and medium businesses. The project follows
the supplied PRD: FastAPI, LangGraph agents, PostgreSQL, Redis/ARQ, Qdrant,
JWT auth, server-rendered login/register/workspace screens, Alembic migrations,
structured logging and Prometheus metrics.

## Run locally

```bash
docker compose up --build
```

Open `http://localhost:8000/register`, create an account, and the app redirects
to the private workspace. The workspace includes an `Add demo email` action that
runs the classifier and business agents immediately.

Create `.env` from `.env.example` when you want to override the local defaults
or add provider credentials.

## Development commands

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload
```

Run tests and checks:

```bash
pytest
ruff check .
mypy app
```

## Architecture

- `app/api` - REST endpoints.
- `app/web` - login, registration and workspace UI.
- `app/application/agents` - LangGraph supervisor and business agents.
- `app/application/services` - use-case services.
- `app/infrastructure/database` - SQLAlchemy models and async sessions.
- `app/infrastructure/mail` - Gmail, Microsoft Graph and IMAP providers.
- `app/infrastructure/vector` - Qdrant indexing and tenant-scoped search.
- `app/infrastructure/llm` - provider-neutral LLM interface.

The default LLM provider is deterministic local rules so the app works without
external API keys. Set `LLM_PROVIDER` and the matching key in `.env` to use a
remote model.

## Demo data

After the containers are running:

```bash
docker compose exec app python scripts/seed.py
```

Default demo login:

- Email: `owner@example.com`
- Password: `ChangeMe123!`
