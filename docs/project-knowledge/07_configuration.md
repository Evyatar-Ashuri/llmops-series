# Configuration and Operations

Phase 1 separates loopback-only `docker-compose.yml` (development) from standalone `docker-compose.production.yml`. For effective production credential scopes, initialization, rotation, volumes and profiles see the [Phase 1 runbook](../remediation/phase-01-infrastructure-hardening.md). The settings below describe development unless stated otherwise.

## Environment Variables

The checked-in `.env.example` is authoritative for documented inputs. Secret values are not included in this knowledge pack.

| Variable | Required by | Purpose / default |
|---|---|---|
| `DATABASE_URL` | API, worker DB, Alembic | Async SQLAlchemy URL; required |
| `SECRET_KEY` | fastapi-users | JWT, reset, and verification token secret; required |
| `OAUTH_STATE_SECRET` | Google router | Signs/validates OAuth state; required |
| `GOOGLE_CLIENT_ID` | Google OAuth client | required |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client | required |
| `FRONTEND_URL` | OAuth/logout redirects | defaults to `http://localhost:5173` |
| `BACKEND_URL` | OAuth callback URL | defaults to `http://localhost:8000` |
| `GOOGLE_OAUTH_REDIRECT_URI` | OAuth callback | optional override; otherwise `{BACKEND_URL}/auth/google/callback` |
| `ENV` | Cookie transport | `production` enables secure cookies; otherwise development |
| `CONFIG_PATH` | model config loader | optional YAML path; otherwise `backend/app/config/config.yaml` |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | PostgreSQL container | supplied through Compose `env_file` |
| `RABBITMQ_DEFAULT_USER`, `RABBITMQ_DEFAULT_PASS`, `RABBITMQ_HOST`, `RABBITMQ_PORT` | Celery | defaults guest/rabbitmq/5672 |
| `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` | Celery | defaults AMQP URL and `rpc://` |
| `VITE_API_BASE_URL` | SPA | API prefix; empty in development for Vite proxy |
| `VITE_APP_URL` | SPA config | documented SPA origin; not read by current application code |
| `VITE_OAUTH_LOGIN_URL` | SPA | OAuth start URL; defaults `/auth/google/authorize` |
| `LANGSMITH_API_KEY`, `GOOGLE_API_KEY` | evaluation script only | required by `run_evaluations.py` |

`QDRANT_HOST`, `QDRANT_PORT`, `REDIS_HOST`, `REDIS_PORT`, `MINIO_ENDPOINT` and `OLLAMA_BASE_URL` now configure their respective clients. Both Ollama clients use the same override, with the original YAML endpoints as development defaults. Production passes credentials for Redis/Qdrant and a bucket-scoped MinIO identity. Dev-only historical storage/broker defaults are provided by the development manifest.

## Model Configuration

`backend/app/config/config.yaml` currently selects:

| Concern | Value |
|---|---|
| Embeddings | Ollama `nomic-embed-text` at `http://host.docker.internal:11434` |
| Chat model | Ollama `mistral`, temperature `0`, same base URL |
| Qdrant | `qdrant:6333`, collection `document_chunks` |
| Retrieval | top 10, MMR, `fetch_k=20`, `lambda_mult=0.5` |

Only provider value `ollama` is supported by `ModelLoader`; a different YAML provider produces a business exception. Dependency metadata contains other LangChain providers, but they are not used by the application path.

## Docker Compose Services

| Service | Image/build | Ports | Persistent volume | Role |
|---|---|---|---|---|
| `app` | `backend/Dockerfile` | 8000 | backend bind mount only | Uvicorn API with reload |
| `celery_worker` | same backend image | none | backend bind mount only | ingestion/message tasks |
| `flower` | same backend image | 5555 | none | Celery monitoring |
| `postgres` | `postgres:17-alpine` | 5432 | `db_data` | relational data |
| `redis` | `redis:7-alpine` | 6379 | `redis_data` | ephemeral status/history; AOF enabled |
| `rabbitmq` | `rabbitmq:3-management` | 5672, 15672 | none declared | Celery broker/management UI |
| `qdrant` | `qdrant/qdrant:latest` | 6333, 6334 | `qdrant_data` | vectors |
| `minio` | `minio/minio:latest` | 9000, 9001 | `minio_data` | document objects/console |

## Startup Order

`app` waits for Qdrant, Redis, PostgreSQL, RabbitMQ, and MinIO to be *started*. `celery_worker` waits for RabbitMQ, PostgreSQL, Redis, MinIO, and Qdrant to be started. `flower` waits for RabbitMQ and the worker. These are not health checks and do not prove a dependency is ready to accept connections.

## Local Commands

| Goal | Command |
|---|---|
| Full backend infrastructure | `docker compose up --build` |
| SPA development server | `cd frontend && npm install && npm run dev` |
| API locally | `cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000` |
| Apply schema | `cd backend && alembic upgrade head` |
| SPA quality commands | `cd frontend && npm run lint` / `npm run build` |
| RAG evaluation | `cd backend && python run_evaluations.py --dataset AgenticAIReportGoldens --evaluator correctness` |

Development migrations still run explicitly. The production manifest has authenticated store checks and a separate migration/grant job; the optional HTTPS proxy serves an operator-supplied SPA build. There is no certificate provisioning or deployment to a real domain in this phase.
