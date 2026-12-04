# LLMOps Series

Full-stack monorepo for a multi-document conversational RAG application.

## Repository Structure

```
llmops-series/
├── backend/          # FastAPI application, Celery workers, migrations
├── frontend/         # React SPA (primary UI)
├── docs/             # Documentation and architecture notes
├── notebook/         # Exploratory Jupyter notebooks
└── docker-compose.yml
```

## Prerequisites

- Docker & Docker Compose
- Python 3.13+ (for local development)
- `.env` file at the repository root (see your team's secrets store)

## Quick Start (Docker)

From the repository root:

```bash
docker compose up --build
```

This is the **development** stack: published ports bind to `127.0.0.1`, including DbGate on port 3000. Start the Vite frontend separately. For production use the standalone `docker-compose.production.yml`, not an override of the dev file. See [private infrastructure, credential setup and existing-volume transitions](docs/remediation/phase-01-infrastructure-hardening.md).

Services:

| Service | URL |
|---|---|
| **Frontend (React)** | http://localhost:5173 |
| API | http://localhost:8000 |
| Flower (Celery) | http://localhost:5555 |
| RabbitMQ Management | http://localhost:15672 |
| MinIO | http://localhost:9001 |

Set `FRONTEND_URL=http://localhost:5173` in `.env` (see `.env.example`). OAuth redirects and logout target the React app. See `docs/spa-migration.md`.

## Local Development (Frontend)

```bash
cd frontend
npm install
npm run dev
```

Requires the backend on `:8000` (Docker or local uvicorn). Vite proxies API paths to the backend.

## Local Development (Backend)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start API
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Database Migrations

From `backend/`:

```bash
alembic revision --autogenerate -m "description"
alembic upgrade head
```

Via Docker:

```bash
docker compose exec app alembic upgrade head
```

See `backend/migrate.md` for more details.

## Evaluations

```bash
cd backend
python run_evaluations.py --dataset AgenticAIReportGoldens --evaluator correctness
```
