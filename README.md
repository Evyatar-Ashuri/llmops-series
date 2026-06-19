# LLMOps Series

Full-stack monorepo for a multi-document conversational RAG application.

## Repository Structure

```
llmops-series/
├── backend/          # FastAPI application, Celery workers, migrations
├── frontend/         # React app (placeholder — not yet implemented)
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

Services:

| Service | URL |
|---|---|
| API | http://localhost:8000 |
| Flower (Celery) | http://localhost:5555 |
| RabbitMQ Management | http://localhost:15672 |
| MinIO | http://localhost:9001 |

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
