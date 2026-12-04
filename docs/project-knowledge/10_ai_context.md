# AI Context: LLMOps Series

## What This Is

Full-stack, user-authenticated conversational RAG over uploaded documents. The current primary UI is `frontend/` (React SPA); `backend/` is FastAPI + Celery. The backend retains deprecated Jinja pages.

## Core Architecture

```text
React/Vite SPA -> FastAPI -> PostgreSQL / Redis / MinIO / RabbitMQ
RabbitMQ -> Celery worker -> MinIO -> loaders/splitter -> Ollama embeddings -> Qdrant
FastAPI chat -> Redis history -> Ollama query rewrite -> Qdrant(session filter) -> Ollama answer
```

- **PostgreSQL:** users, OAuth accounts, sessions, durable messages.
- **Redis:** `session:{id}:meta`, `:messages`, `:ingestion`; TTL defaults to 24h. It is a cache, not durable history.
- **MinIO:** original files in `documents` bucket at `{user_id}/{session_id}/{random}_{safe_name}`.
- **Qdrant:** one `document_chunks` collection. Chunks receive `metadata.session_id`; retrieval filters on it.
- **RabbitMQ/Celery:** async ingestion and async persistence of each completed message pair.
- **Ollama defaults:** `mistral` for chat and `nomic-embed-text` for embeddings. Read `backend/app/config/config.yaml` before changing model behavior.

## Essential Workflows

### Login

SPA `/login` sends browser to `GET /auth/google/authorize`. Google callback is FastAPI, not React. API sets HttpOnly `rag_auth` JWT then redirects to `FRONTEND_URL/chat`. Protected SPA routes call `/auth/google/me`; fetches include cookies.

### Session and Upload

1. `POST /sessions` creates a PostgreSQL `ChatSession` titled `New Chat N`.
2. `POST /upload` accepts multipart `session_id` and `files`, stores originals in MinIO, marks Redis `processing`, and queues `ingest_document_task`.
3. Task verifies session ownership, creates a temporary directory, downloads files, loads/splits/embeds/indexes chunks, then creates Redis session and sets `ready`.
4. SPA polls `/sessions/{id}/ingestion-status` every 2 seconds while it has locally processing files.

### Chat

`POST /chat` accepts `session_id` and text. `ChatService` verifies ownership; hydrates Redis history from PostgreSQL on cache miss; builds `ConversationalRAG`; rewrites question, retrieves Qdrant chunks filtered by session, then answers with a retrieved-context-only prompt. It updates Redis and enqueues PostgreSQL message persistence after success.

### Delete

`DELETE /sessions/{id}` authorizes owner and deletes MinIO prefix, Qdrant session vectors, Redis keys, then PostgreSQL messages/session. No transaction crosses those stores; no per-document delete exists.

## Must-Know Files

| Purpose | File |
|---|---|
| FastAPI composition | `backend/app/main.py` |
| API contracts | `backend/app/api/routes/`, `backend/app/api/schemas/` |
| DI composition | `backend/app/core/container/` |
| Auth/OAuth/cookies | `backend/app/auth/`, `backend/app/api/routes/auth.py` |
| Services | `backend/app/services/` |
| Workers | `backend/app/worker/tasks/`, `backend/app/worker/db.py` |
| RAG | `backend/app/rag/`, `backend/app/prompts/prompt_library.py` |
| Infra adapters | `backend/app/repositories/` |
| Model/retriever config | `backend/app/config/config.yaml` |
| Compose topology | `docker-compose.yml` |
| SPA routes | `frontend/src/routes/index.tsx` |
| SPA HTTP API | `frontend/src/api/client.ts` and `frontend/src/api/*.api.ts` |
| SPA workflow hooks | `frontend/src/hooks/` |
| SPA stores | `frontend/src/stores/` |

## Implementation Conventions

- Backend route -> service -> Protocol -> repository adapter. Use container factories and FastAPI `Depends`; do not instantiate request SQLAlchemy sessions globally.
- SQLAlchemy is async; Celery entry points are sync functions wrapping an async helper and use worker `AsyncSessionLocal` with `NullPool`.
- Use `DocumentPortalException` for established domain failure patterns; it maps to HTTP 400.
- SPA uses React Query for server state and Zustand for client workspace state. All requests use `apiFetch` so cookies and 401 handling are consistent.
- Do not return new `[]`/`{}` fallbacks from Zustand selectors; use `EMPTY_CHAT_MESSAGES` / `EMPTY_UPLOAD_FILES`.
- No automated test suite exists. Frontend scripts: `npm run lint`, `npm run build`. Database changes use Alembic.

## Important Caveats

1. **Upload mismatch:** API/UI accepts PDF, DOCX, TXT, PPTX, Markdown, CSV, XLSX, XLS; active loader accepts only PDF/DOCX/TXT. Do not claim all allowed formats are ingestible.
2. **Configuration mismatch:** Compose exports several host variables that current code does not consume; Redis/MinIO are hard-coded to Docker names and Qdrant/Ollama are YAML-configured.
3. **Docs may be historical:** `docs/frontend-architecture.md` and `docs/async-session-root-cause.md` include proposed/older states. Current code shows sessions/history/status/deletion APIs and worker `NullPool`; treat code as source of truth.
4. **Legacy UI:** `backend/templates/`, `backend/static/`, and `pages.py` are deprecated but still running at port 8000.
5. **Blocking operations:** MinIO/Redis synchronous SDK work happens in async methods; ingestion retains its DB session across long RAG work.
6. **No frontend Compose service:** run Vite separately in development. Ollama is external to Compose.

## Terminology

- **Session:** a PostgreSQL chat session owned by one user; the unit of document/index isolation.
- **Ready for chat:** Redis status is `ready` or Redis session meta key exists.
- **Ingestion status:** `idle`, `processing`, `ready`, `failed`, stored in Redis.
- **Document chunks:** LangChain `Document` fragments stored as vectors in Qdrant.
- **LCEL chain:** the LangChain chain that contextualizes input, retrieves chunks, formats context, and invokes QA.

Read `01_project_overview.md` through `09_future_work.md` for expanded context. This file is intentionally optimized as the first document an AI assistant should read.
