# AI Office Mail Agent

Multi-tenant AI mail agent for small and medium businesses. The project follows
the supplied PRD: FastAPI, LangGraph agents, PostgreSQL, Redis/ARQ, Qdrant,
JWT auth, server-rendered login/register/workspace screens, Alembic migrations,
structured logging and Prometheus metrics.

## Run locally

```bash
docker compose up --build
```

Open `http://localhost:4200/register`, create an account, and the Angular app
redirects to the private workspace. The backend API is available on
`http://localhost:8000`.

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
- `frontend` - Angular login, registration and workspace UI.
- `app/web` - legacy server-rendered fallback screens.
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

## GitHub Actions deployment

Production deploy is configured in `.github/workflows/deploy.yml`. It connects
to the server over SSH, uploads the repository, and runs:

```bash
docker compose -f docker-compose.prod.yml up -d --build --remove-orphans
```

Target server:

- Host: `95.158.64.196`
- SSH port: `2222`
- SSH user: `webaby`
- Default app directory: `/home/webaby/email-agent`

Create these GitHub repository secrets in `Settings -> Secrets and variables -> Actions`:

```text
PROD_SSH_HOST=95.158.64.196
PROD_SSH_PORT=2222
PROD_SSH_USER=webaby
PROD_SSH_PRIVATE_KEY=<private key with access to the server>
PROD_APP_DIR=/home/webaby/email-agent
```

On the server, prepare the app directory and production env file once:

```bash
ssh -p 2222 webaby@95.158.64.196
mkdir -p /home/webaby/email-agent
cd /home/webaby/email-agent
```

Create `/home/webaby/email-agent/.env` with at least:

```env
APP_SECRET_KEY=replace-with-long-random-secret
POSTGRES_PASSWORD=replace-with-strong-db-password
APP_PORT=8000
FRONTEND_PORT=80
FRONTEND_ORIGINS=http://95.158.64.196
LLM_PROVIDER=ollama
LLM_MODEL=gemma3:latest
OLLAMA_BASE_URL=http://host.docker.internal:11434
```

If Ollama runs on the server host, `docker-compose.prod.yml` maps
`host.docker.internal` to the Docker host gateway for the `app` and `worker`
containers.

On the server, make sure Ollama accepts connections from Docker containers:

```bash
systemctl cat ollama
curl http://127.0.0.1:11434/api/tags
```

If containers cannot reach Ollama, configure the service with:

```bash
sudo systemctl edit ollama
```

and add:

```ini
[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"
```

Then restart it:

```bash
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

The workflow runs automatically on pushes to `main`, and can also be started
manually from the GitHub Actions tab.
