# Backend

## Layout

| Path | Responsibility |
|---|---|
| `backend/app/main.py` | FastAPI application, CORS, static mount, router registration, exception handlers |
| `app/api/routes/` | HTTP endpoints: auth, chat, health, legacy pages, sessions, upload |
| `app/api/schemas/` | Pydantic request/response DTOs |
| `app/auth/` | async SQLAlchemy setup, fastapi-users manager/schemas/Google OAuth client |
| `app/core/` | configuration loading, model loading, logging, templates, exceptions, DI container |
| `app/domain/repositories/` | Protocol interfaces consumed by services |
| `app/models/` | SQLAlchemy `User`, `OAuthAccount`, `ChatSession`, `ChatMessage` models |
| `app/repositories/` | Concrete database, Redis, MinIO, Qdrant, and Celery adapters |
| `app/services/` | Application workflows and session-title/deletion helpers |
| `app/rag/document_ingestion/` | document loaders, chunker, ingestor, local-file helper |
| `app/rag/document_chat/` | retrieval chain, context formatter, RAG facade |
| `app/prompts/` | Prompt templates and registry |
| `app/worker/` | Celery config, worker-only SQLAlchemy session factory, tasks |
| `backend/migrations/` | Alembic environment and schema revisions |
| `backend/static/`, `backend/templates/` | Deprecated Jinja/vanilla-JS user interface |

## Startup and Dependency Flow

1. Importing `app.main` constructs `FastAPI`, mounts `/static`, and includes application routers.
2. Importing auth/database modules requires `DATABASE_URL`; auth/service requires `SECRET_KEY`, `GOOGLE_CLIENT_ID`, and `GOOGLE_CLIENT_SECRET`; auth routes require `OAUTH_STATE_SECRET`. Missing values fail import/startup.
3. Importing `qdrant_repository` loads YAML configuration and constructs Ollama embeddings. Its Qdrant collection is created lazily on first add.
4. A request that needs SQL data receives a new `AsyncSession` from `get_async_session()` and a repository wrapping it. Shared Redis/MinIO/Celery adapters come from `@lru_cache` factories.
5. Worker tasks use `app/worker/db.py`, whose SQLAlchemy engine uses `NullPool`, then run an async function with `asyncio.run()`.

## Data Models

| Model/table | Key fields and relationships |
|---|---|
| `User` / `user` | fastapi-users UUID identity fields plus optional `full_name`, `picture_url`; owns OAuth accounts and sessions |
| `OAuthAccount` / `oauth_accounts` | fastapi-users OAuth token/account data; cascades from user |
| `ChatSession` / `chat_sessions` | UUID, optional title, `user_id`, timestamps; cascades messages on deletion |
| `ChatMessage` / `chat_messages` | UUID, session/user IDs, `role`, text content, creation time |

Schema is created incrementally by `8e6ec9daafac_initial_migration.py`, `d50c4368e5f3_add_chat_sessions.py`, and `a1b2c3d4e5f6_add_chat_messages.py`.

## Services

| Service | Workflow |
|---|---|
| `ChatService` | Validates message/session ownership; hydrates Redis history from PostgreSQL on cache miss; invokes session RAG; appends Redis messages; enqueues durable persistence |
| `IngestionService` | Validates the session owner; marks Redis status; downloads objects into `TemporaryDirectory`; invokes synchronous ingestion; initializes Redis session and marks ready; marks failed on error |
| `SessionService` | Creates numbered `New Chat N` titles; lists session status/document counts; restores messages/documents/status after ownership check |
| `SessionDeletionService` | Authorizes ownership, then cleans MinIO → Qdrant → Redis → PostgreSQL; stops and returns an error if any step fails |

Deletion is ordered but not transactional across stores: a later failure can leave previously deleted resources removed. This is current behavior, not an inferred defect.

## Repositories and Ports

| Port | Implementations / use |
|---|---|
| `ChatSessionRepository` | `SQLAlchemyChatSessionRepository`; creates/lists/owns/deletes sessions |
| `ChatMessageRepository` | `SQLAlchemyChatMessageRepository`; saves batches and lists the last 100 for restoration |
| `SessionRepository` | `RedisSessionRepository` in production wiring; `InMemorySessionRepository` exists but is not wired |
| `FileStorage` | `MinioFileStorage` |
| `TaskQueue` | `CeleryTaskQueue` |
| Vector access | `QdrantRepository` is used directly rather than through a domain protocol |

## Important Decisions and Constraints

- The web DB engine and worker DB engine are intentionally separate. The worker uses `NullPool`, which reflects the documented response to prior cross-event-loop pooling concerns. The older root-cause document describes an earlier worker implementation and is not fully current.
- Repository methods are often declared `async` even when their MinIO/Redis SDK calls are synchronous; those calls can block the event loop.
- Ingestion holds a worker database session while downloading, loading, embedding, and indexing. `docs/async-session-root-cause.md` still recommends narrowing that scope; this is not yet reflected in `IngestionService`.
- Qdrant's one collection is partitioned logically, not physically, by metadata session filter.
- Generic `DocumentPortalException` becomes HTTP 400; uncaught exceptions become HTTP 500 through global handlers.
- The legacy `build_ingestion_service_for_worker()` factory constructs a session without a context manager and is exported but unused by current Celery tasks.
