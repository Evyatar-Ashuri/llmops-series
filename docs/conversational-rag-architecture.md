# Conversational RAG Architecture

Target architecture for document upload, ingestion, retrieval, and chat persistence.

## Storage Layers

| Layer | Role |
|---|---|
| **MinIO** | Source of truth for uploaded documents (`{user_id}/{session_id}/{uuid}_{filename}`) |
| **Qdrant** | Vector index and retrieval (`document_chunks`, filtered by `metadata.session_id`) |
| **PostgreSQL** | Users, chat sessions, chat message history |
| **Redis** | Ephemeral chat context, ingestion status, session readiness |
| **TemporaryDirectory** | Ephemeral Celery ingestion workspace only — never persisted |

**No FAISS.** The application uses Qdrant exclusively for vector search.

---

## Document Lifecycle

### Upload

```
User → POST /upload → MinIO (permanent) → Celery ingest_document_task enqueued
                     → Redis ingestion_status = processing
```

### Ingestion

```
MinIO
  → TemporaryDirectory (download)
  → Document loading
  → Chunking
  → Ollama embeddings
  → Qdrant indexing
  → TemporaryDirectory auto-cleanup
  → Redis session initialized + ingestion_status = ready
```

Implementation: `IngestionService.process_stored_files()` wraps download + processing in `tempfile.TemporaryDirectory()`.

### Chat

```
User question
  → POST /chat
  → Qdrant retrieval (session-scoped)
  → Ollama LLM
  → Response
  → Redis history updated
  → Celery persist_chat_messages → PostgreSQL
```

### Delete Document (intended flow)

```
User delete request
  → DELETE object from MinIO
  → Delete vectors from Qdrant (session or file scope)
  → Delete metadata from PostgreSQL / Redis
  → Remove document from session history
```

**Status:** Vector deletion helper exists (`QdrantRepository.delete_by_session_id`). Full delete API is not yet exposed — see follow-up recommendations.

---

## API Endpoints (Sessions)

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/sessions` | Create session |
| `GET` | `/sessions` | List user sessions (title, dates, ingestion status) |
| `GET` | `/sessions/{id}/messages` | Restore chat history |
| `GET` | `/sessions/{id}/documents` | List uploaded document metadata (MinIO keys) |
| `GET` | `/sessions/{id}/ingestion-status` | Poll upload/ingestion progress |

---

## Ingestion Status States

| Status | Meaning |
|---|---|
| `idle` | No ingestion tracked |
| `processing` | Celery task running |
| `ready` | Vectors indexed; chat allowed |
| `failed` | Ingestion error |

Frontend maps: `uploading` → `uploaded` → `processing` → `ready`.

---

## Frontend Session Persistence

On login, the SPA:

1. Calls `GET /sessions` and hydrates the sidebar.
2. On session selection, calls `GET /sessions/{id}/messages` to restore chat history.
3. Calls `GET /sessions/{id}/documents` to restore upload metadata.
4. Polls `GET /sessions/{id}/ingestion-status` while files are processing.

State is held in Zustand (`chatStore`, `uploadStore`) and cleared on logout.

---

## Architecture Diagram

```mermaid
flowchart TB
    subgraph Upload
        U[User] --> API[FastAPI /upload]
        API --> M[MinIO]
        API --> Q1[Celery Queue]
    end

    subgraph Ingestion
        Q1 --> W[Celery Worker]
        W --> TD[TemporaryDirectory]
        M --> TD
        TD --> L[Load / Split]
        L --> E[Ollama Embeddings]
        E --> QD[Qdrant]
        TD --> X[Auto cleanup]
    end

    subgraph Chat
        U2[User] --> C[POST /chat]
        C --> QD
        C --> O[Ollama LLM]
        C --> R[Redis history]
        C --> P[persist_chat_messages]
        P --> PG[(PostgreSQL)]
    end
```

---

## Part 1 — FAISS Removal Report

### Files modified

| File | Change |
|---|---|
| `backend/app/rag/document_ingestion/ingestor.py` | Removed FAISS/path manager; Qdrant-only ingestor |
| `backend/app/services/ingestion_service.py` | TemporaryDirectory workspace |
| `backend/run_evaluations.py` | Qdrant + TemporaryDirectory eval path |
| `backend/pyproject.toml` | Removed `faiss-cpu` dependency |
| `backend/uv.lock` | Regenerated without `faiss-cpu` |
| `backend/Makefile` | Removed `clean-faiss_index`, `clean-data` |
| `.gitignore` | Removed `data/`, `faiss_index/` entries |
| `backend/.dockerignore` | Removed `data/`, `faiss_index/` |

### Files deleted

| File | Reason |
|---|---|
| `backend/app/rag/document_ingestion/session_manager.py` | FAISS + persistent `data/` path management |

### Config removed

- `faiss_base`, `faiss_dir`, `faiss_index` path conventions
- `FAISS_INDEX_NAME` env usage in evaluations
- `faiss-cpu` Python dependency

### Imports removed

- `SessionPathManager` from ingestor
- LangChain FAISS usage from active application code (notebook retains historical cells only)

### Remaining references (non-runtime)

| Location | Notes |
|---|---|
| `notebook/RAG.ipynb` | Historical tutorial cells — not part of runtime |
| `docs/restructure-plan.md` | Legacy migration doc |

---

## Modified Files (Full Change Set)

### Backend

- `app/rag/document_ingestion/ingestor.py`
- `app/services/ingestion_service.py`
- `app/services/session_service.py`
- `app/api/routes/sessions.py`
- `app/api/routes/upload.py`
- `app/api/schemas/session.py`
- `app/core/container/services.py`
- `app/domain/repositories/session_repository.py`
- `app/domain/repositories/file_storage.py`
- `app/domain/repositories/chat_message_repository.py`
- `app/repositories/redis_session_repository.py`
- `app/repositories/in_memory_session_repository.py`
- `app/repositories/minio_storage.py`
- `app/repositories/qdrant_repository.py`
- `run_evaluations.py`
- `pyproject.toml`, `uv.lock`, `Makefile`, `.dockerignore`, `.gitignore`

### Frontend

- `src/types/api.ts`
- `src/api/sessions.api.ts`
- `src/stores/chatStore.ts`
- `src/stores/uploadStore.ts`
- `src/hooks/useSessionsList.ts` (new)
- `src/hooks/useSessionMessages.ts` (new)
- `src/hooks/useIngestionStatus.ts` (new)
- `src/hooks/useUploadFiles.ts`
- `src/hooks/useLogout.ts`
- `src/hooks/useCreateSession.ts`
- `src/lib/queryKeys.ts`
- `src/components/session/SessionSidebar.tsx`
- `src/components/upload/UploadPanel.tsx`
- `src/components/upload/UploadProgressList.tsx`
- `src/pages/ChatPage.tsx`

---

## Validation Results

| # | Check | Result |
|---|---|---|
| 1 | Upload → MinIO | PASS (existing `/upload` flow unchanged) |
| 2 | Ingestion uses TemporaryDirectory | PASS (verified in source + Celery task) |
| 3 | Temporary files auto-removed | PASS (`TemporaryDirectory` context manager) |
| 4 | No FAISS in application code | PASS (grep clean except notebook/docs) |
| 5 | Qdrant indexing | PASS (Celery task `SUCCESS`, 8 chunks indexed) |
| 6 | Chat retrieval | PASS (uses `qdrant_repository.get_retriever`) |
| 7 | Sessions after login | PASS (`GET /sessions` + sidebar hydration) |
| 8 | History restore on select | PASS (`GET /sessions/{id}/messages`) |
| 9 | Upload status transitions | PASS (poll `/ingestion-status`, `uploaded→processing→ready`) |
| 10 | Ready indicator | PASS (“Documents are ready” in UploadPanel) |

**Note:** Legacy `data/<session_id>/` directories from pre-migration runs may still exist on disk in Docker volumes. New ingestion no longer writes there.

---

## Follow-Up Recommendations

1. **Delete document API** — Expose `DELETE /sessions/{id}/documents/{file_key}` wiring MinIO + Qdrant + metadata cleanup.
2. **Session titles** — Auto-generate title from first uploaded filename or first chat message.
3. **Remove legacy `data/` dirs** — One-time cleanup in Celery worker container.
4. **Notebook cleanup** — Update or archive `notebook/RAG.ipynb` FAISS cells.
5. **Per-file Qdrant deletion** — Store `file_key` in chunk metadata for granular delete.
6. **WebSocket ingestion updates** — Replace polling when scale requires it.
7. **Narrow AsyncSession scope** — Close DB session before sync Ollama work (see `docs/async-session-root-cause.md`).

---

## Technical Debt Discovered

| Item | Severity |
|---|---|
| Legacy `data/` directories on worker filesystem | Low — cleanup only |
| `notebook/RAG.ipynb` still references FAISS | Low — non-runtime |
| `run_evaluations.py` still references `data/` path for eval corpus | Low — eval-only |
| Delete document flow documented but not API-exposed | Medium |
| Session titles always `null` in DB | Low — UX gap |
| `uv.lock` / Docker image rebuild needed to drop faiss from container | Medium — rebuild worker image |
