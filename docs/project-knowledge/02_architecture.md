# Architecture

## Runtime Topology

```mermaid
flowchart LR
  Browser[Browser]
  SPA[React SPA\nVite :5173]
  API[FastAPI app\n:8000]
  Worker[Celery worker]
  Broker[(RabbitMQ\n:5672)]
  PG[(PostgreSQL\n:5432)]
  Redis[(Redis\n:6379)]
  MinIO[(MinIO\nAPI :9000, console :9001)]
  Qdrant[(Qdrant\n:6333)]
  Ollama[Ollama host service\n:11434]
  Flower[Flower\n:5555]
  Google[Google OAuth]

  Browser --> SPA
  SPA -->|Vite proxy in development| API
  Browser -->|OAuth redirects| Google
  Google --> API
  API --> PG
  API --> Redis
  API --> MinIO
  API --> Broker
  Broker --> Worker
  Worker --> PG
  Worker --> Redis
  Worker --> MinIO
  Worker --> Qdrant
  API --> Qdrant
  API --> Ollama
  Worker --> Ollama
  Flower --> Broker
```

`docker-compose.yml` starts every node above except Browser/SPA and Ollama. The app and worker use `host.docker.internal:11434` through `config.yaml`; Docker Compose also sets `OLLAMA_BASE_URL`, but application model configuration reads the YAML base URLs rather than that environment variable.

## Component Responsibilities

| Component | Responsibility | Source of truth / lifetime |
|---|---|---|
| React SPA | Login, session workspace, upload UI, chat UI, client cache/state | Browser memory; theme preference in local storage |
| FastAPI app | HTTP API, auth/OAuth callback, request-scoped DB dependencies | Stateless process aside from cached clients |
| Celery worker | Async ingestion and chat-message persistence | Long-lived worker process |
| PostgreSQL | User/OAuth records, `chat_sessions`, `chat_messages` | Durable |
| Redis | Session existence, message history, ingestion status; 24-hour TTL | Ephemeral |
| MinIO | Original uploads under `{user_id}/{session_id}/{id}_{name}` | Durable object storage |
| Qdrant | Shared `document_chunks` collection; metadata filter isolates sessions | Durable vector index |
| RabbitMQ | Celery broker and RPC result transport | Queue/broker |
| Ollama | Chat generation and embedding service | External dependency |

## Application Layers

The backend follows a ports/adapters shape:

```mermaid
flowchart TB
  Routes[API routers / FastAPI dependencies] --> Services[Application services]
  Services --> Ports[Domain repository Protocols]
  Ports --> Adapters[SQLAlchemy / Redis / MinIO / Celery adapters]
  Services --> RAG[RAG orchestration]
  RAG --> Qdrant[Qdrant repository]
  RAG --> Ollama[ModelLoader / Ollama]
```

- **Routes** validate/authorize and delegate.
- **Services** own business workflows (`ChatService`, `IngestionService`, `SessionService`, `SessionDeletionService`).
- **Domain protocols** in `backend/app/domain/repositories/` define service-facing interfaces.
- **Repositories** implement infrastructure access.
- **Container factories** in `backend/app/core/container/` compose dependencies. Redis, MinIO, and Celery adapters are cached; SQLAlchemy repositories are request/task scoped.

## Authentication

Google returns the authorization code to FastAPI at `BACKEND_URL/auth/google/callback`. FastAPI validates OAuth state, obtains Google identity, uses fastapi-users to create/update the user, issues a JWT in the HttpOnly `rag_auth` cookie, then redirects the browser to `FRONTEND_URL/chat`.

The SPA sends `credentials: "include"` for every API fetch, and its protected layout calls `GET /auth/google/me`. Cookie lifetime is 24 hours, SameSite is `lax`, and `secure` is enabled only when `ENV=production`.

## Deployment Status

The current Compose configuration is development-oriented: bind mounts backend source, runs Uvicorn with `--reload`, uses `latest` images for Qdrant and MinIO, and has permissive CORS (`allow_origins=["*"]`). `docs/spa-migration.md` describes an intended production reverse-proxy topology, but no nginx config, frontend Dockerfile, CI deployment definition, or production manifest exists in the repository.

## Data Isolation

Session isolation is implemented in several layers:

- PostgreSQL session access is queried with both `session_id` and `user_id` for normal read/chat operations.
- MinIO objects are namespaced by user and session.
- Qdrant retrieval filters `metadata.session_id`.
- Redis keys use `session:{session_id}:*` but do not include user ID; application authorization is performed before Redis access.
