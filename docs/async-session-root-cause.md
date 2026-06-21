# AsyncSession Root Cause Analysis

**Error:** `asyncpg.exceptions.InterfaceError: cannot perform operation: another operation is in progress`

**Reported call chain:** `ingestion_service.py` → `chat_session_repository.get_user_session()` → `self.db.execute()`

**Scope:** Investigation only — no fixes implemented.

---

## Executive Summary

The failure is **not** caused by two application coroutines sharing one `AsyncSession` instance. The worker task uses a single coroutine and creates a fresh `AsyncSession` per task via `async with async_session_maker()`.

The root cause is a **lifecycle mismatch** between:

1. A **process-global** async SQLAlchemy engine/session factory (`app/auth/database.py`), and
2. **Per-task** ephemeral event loops created by `asyncio.run()` inside Celery sync task functions.

Connections checked out under a closed event loop can re-enter the pool in a dirty state. The next task (or a Celery retry of the same task) checks out that connection and fails on the first `await db.execute(...)`, which surfaces at `get_user_session()`.

A secondary contributing factor is that the `AsyncSession` is held open for the **entire ingestion pipeline** (MinIO download + synchronous document loading/splitting/Ollama embeddings/Qdrant writes), keeping a PostgreSQL connection checked out during long blocking work.

---

## 1. AsyncSession Lifecycle Trace

### 1.1 FastAPI request path (working)

```
HTTP request
  └─ FastAPI Depends(get_async_session)
       └─ auth/database.py: async with async_session_maker() as session
            └─ yield session  (request-scoped)
                 └─ Depends(get_chat_session_repository)
                      └─ SQLAlchemyChatSessionRepository(db=session)
                           └─ service method → await self.db.execute(...)
  └─ end of request → session context exits → connection returned to pool
```

| Property | Value |
|---|---|
| Created | Per HTTP request in `get_async_session()` |
| Scope | Request-scoped (generator dependency) |
| Singleton? | **No** — new session per request |
| Event loop | Uvicorn’s long-lived loop |
| Reused across tasks? | **No** |

### 1.2 Celery ingestion path (failing)

```
ingest_document_task()                    # sync Celery entrypoint
  └─ asyncio.run(run())                   # NEW event loop per task invocation
       └─ async with async_session_maker() as db   # ingestion_tasks.py:18
            └─ SQLAlchemyChatSessionRepository(db)  # task-local, bound to db
                 └─ IngestionService(
                      session_repository=get_session_repository(),   # @lru_cache singleton (Redis)
                      chat_session_repository=...,                   # task-local
                      file_storage=get_file_storage(),               # @lru_cache singleton (MinIO)
                    )
                 └─ await process_stored_files(...)
                      ├─ await get_user_session()          ← DB execute (line 37–40)
                      ├─ await file_storage.download_file()  (sync MinIO in async def)
                      ├─ ingestor.build_retriever_from_paths()  (SYNC — load/split/embed/Qdrant)
                      └─ session_repository.create()       (sync Redis — no AsyncSession)
            └─ context exit → session close
  └─ event loop destroyed
```

| Property | Value |
|---|---|
| Created | `ingestion_tasks.py:18` — `async with async_session_maker() as db` |
| Scope | Intended task-scoped, but spans entire long-running pipeline |
| Singleton? | **Session object: No.** **Engine/pool: Yes** (module-global) |
| Event loop | New loop per `asyncio.run()` call |
| Reused across Celery tasks? | **Session object: No.** **Pooled connections: Yes** |
| Shared by coroutines? | **No** — single `run()` coroutine, no `create_task` / `gather` |

### 1.3 Alternate worker factory (unused, latent bug)

`app/core/container/worker.py`:

```python
def build_ingestion_service_for_worker() -> IngestionService:
    db = async_session_maker()  # ← NOT async with; session never entered/exited properly
    ...
```

This function is exported from `app/core/container/__init__.py` but **is not called** by `ingestion_tasks.py`. If used, it would create an improperly initialized session and could corrupt pool state.

### 1.4 Chat persistence path (separate engine)

`app/worker/tasks/chat_tasks.py` uses `app/worker/db.py` → `AsyncSessionLocal` (a **second** global engine, same `DATABASE_URL`). Same `asyncio.run()` anti-pattern, but ingestion does not use this module.

---

## 2. Where AsyncSession Is Created

| Location | Mechanism | Used by |
|---|---|---|
| `auth/database.py:20–23` | `async_session_maker = async_sessionmaker(engine, ...)` | FastAPI + **ingestion Celery task** |
| `auth/database.py:26–28` | `get_async_session()` generator | FastAPI Depends only |
| `worker/db.py:11–15` | `AsyncSessionLocal = async_sessionmaker(...)` | `chat_tasks.py` only |
| `ingestion_tasks.py:18` | `async with async_session_maker() as db` | Ingestion worker |
| `worker.py:13` | `db = async_session_maker()` (incorrect) | Unused |

**Engine singletons:** Both `auth/database.py` and `worker/db.py` create module-level `create_async_engine(DATABASE_URL)` instances at import time. They persist for the lifetime of the worker process.

---

## 3. Singleton vs Task Scope — DI Container

### `@lru_cache` singletons (safe — not session-bound)

From `app/core/container/repositories.py`:

| Factory | Returns | Session-bound? |
|---|---|---|
| `get_file_storage()` | `MinioFileStorage` | No |
| `get_session_repository()` | `RedisSessionRepository` | No |
| `get_task_queue()` | `CeleryTaskQueue` | No |

### Request-scoped (FastAPI only)

| Factory | Returns | Session-bound? |
|---|---|---|
| `get_chat_session_repository(db=Depends(get_async_session))` | `SQLAlchemyChatSessionRepository` | Yes — per request |
| `get_chat_message_repository(db=Depends(get_async_session))` | `SQLAlchemyChatMessageRepository` | Yes — per request |

### Worker task (manual wiring)

`ingestion_tasks.py` correctly constructs a **task-local** `SQLAlchemyChatSessionRepository(db)` but incorrectly relies on the **FastAPI-oriented** global `async_session_maker` from `auth/database.py` inside a Celery + `asyncio.run()` context.

---

## 4. Concurrent Access — Exact Failure Point

### 4.1 Application-level line (where the exception surfaces)

```39:45:backend/app/repositories/sqlalchemy_chat_session_repository.py
        result = await self.db.execute(
            select(ChatSession).where(
                ChatSession.id == session_id,
                ChatSession.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()
```

Called from:

```37:40:backend/app/services/ingestion_service.py
            session = await self.chat_session_repository.get_user_session(
                session_id=session_id,
                user_id=user_id,
            )
```

### 4.2 Architectural line (where the unsafe lifecycle begins)

```17:31:backend/app/worker/tasks/ingestion_tasks.py
        async def run():
            async with async_session_maker() as db:
                chat_session_repository = SQLAlchemyChatSessionRepository(db)

                service = IngestionService(
                    session_repository=get_session_repository(),
                    chat_session_repository=chat_session_repository,
                    file_storage=get_file_storage(),
                )

                await service.process_stored_files(
                    session_id=UUID(session_id),
                    user_id=UUID(user_id),
                    file_keys=file_keys,
                )
```

### 4.3 What “concurrent access” actually means here

There is **no** evidence of two coroutines calling `self.db.execute()` on the same `AsyncSession` concurrently within one task.

The asyncpg error means **one underlying PostgreSQL connection** already has an in-progress protocol operation when `execute()` is invoked. In this architecture, that happens because:

1. **Prior `asyncio.run()` cycle:** A previous task (or a Celery retry of the same task) used a connection on event loop A. Loop A was destroyed when `asyncio.run()` returned, but the connection was returned to the **shared pool** without being reset for loop B.

2. **Next `asyncio.run()` cycle:** The new loop checks out the same connection from the global pool. The first `await db.execute()` in `get_user_session()` collides with stale in-progress state on that connection → `InterfaceError`.

3. **Celery retry amplifies the problem:** `ingestion_tasks.py` retries on any exception (`max_retries=3`, `countdown=5`). A first attempt may complete document loading/splitting/Ollama (as observed) and then fail during session teardown or a later step; the retry’s **first** DB call hits the poisoned connection.

4. **Wide session scope (contributing):** The session at `ingestion_tasks.py:18` wraps synchronous `build_retriever_from_paths()` (lines 64–69 in `ingestion_service.py`), which can run for minutes. The DB connection stays checked out but idle during blocking CPU/network work, increasing the chance of timeout, partial cleanup, or pool return in a bad state.

---

## 5. Object Ownership Diagram

```mermaid
flowchart TB
    subgraph WorkerProcess["Celery worker process (long-lived)"]
        Engine["engine<br/>auth/database.py<br/>MODULE GLOBAL"]
        Pool["Connection pool<br/>shared across tasks"]
        Engine --> Pool

        FS["get_file_storage()<br/>@lru_cache SINGLETON"]
        RS["get_session_repository()<br/>@lru_cache SINGLETON"]
    end

    subgraph TaskN["ingest_document_task invocation N"]
        AR["asyncio.run()<br/>creates + destroys event loop"]
        SM["async_session_maker()<br/>TASK-LOCAL AsyncSession"]
        CSR["SQLAlchemyChatSessionRepository<br/>TASK-LOCAL"]
        IS["IngestionService<br/>TASK-LOCAL"]

        AR --> SM
        Pool -->|"checkout connection"| SM
        SM --> CSR
        CSR --> IS
        FS --> IS
        RS --> IS
    end

    subgraph TaskN1["Task N+1 or retry"]
        AR2["asyncio.run()<br/>NEW event loop"]
        SM2["new AsyncSession"]
        BAD["get_user_session()<br/>await db.execute()<br/>FAILS: stale connection"]
        AR2 --> SM2
        Pool -->|"may reuse dirty connection"| SM2
        SM2 --> BAD
    end

    TaskN -->|"loop destroyed;<br/>connection returned to pool"| Pool
    Pool --> TaskN1
```

### Ownership summary

| Object | Owner / lifetime | Shared across Celery tasks? |
|---|---|---|
| `engine` | Worker process, import time | **Yes** |
| Connection pool | Worker process | **Yes** |
| `AsyncSession` (`db`) | Single task’s `async with` block | **No** |
| `SQLAlchemyChatSessionRepository` | Single task | **No** |
| `IngestionService` | Single task | **No** |
| `MinioFileStorage` / `RedisSessionRepository` | `@lru_cache` singleton | **Yes** (stateless clients) |

---

## 6. Root Cause (concise)

**Primary:** Global async SQLAlchemy engine + `asyncio.run()` per Celery task causes **cross-event-loop connection pool reuse**. asyncpg connections are not safe to reuse across destroyed event loops without explicit disposal or a loop-safe pool strategy.

**Secondary:** `AsyncSession` scope in `ingestion_tasks.py:18` spans long synchronous ingestion work, keeping a DB connection checked out unnecessarily and worsening cleanup/retry behavior.

**Not the cause:** Singleton `@lru_cache` repositories (`get_file_storage`, `get_session_repository`) — they do not hold or share `AsyncSession`.

**Latent:** `build_ingestion_service_for_worker()` creates a session without `async with` (never used today).

**Not the cause:** Multiple coroutines sharing one `AsyncSession` in the current ingestion code path.

---

## 7. Recommended Fix (document only)

### 7.1 Required — fix engine/event-loop lifecycle in the worker

Pick one strategy (in order of preference):

1. **Dedicated worker DB module with `NullPool` or per-task disposal**
   - Consolidate on `app/worker/db.py` (or a new `worker/database.py`).
   - Configure `create_async_engine(..., poolclass=NullPool)` for Celery, **or** call `await engine.dispose()` after each task’s `asyncio.run()` completes.
   - Do **not** reuse `auth/database.py` engine from Celery tasks.

2. **Persistent worker event loop**
   - Start one asyncio loop when the Celery worker process starts (worker init signal).
   - Schedule coroutines with `asyncio.run_coroutine_threadsafe()` or run all async work on that loop.
   - Avoid repeated `asyncio.run()` in the same process.

3. **Minimum mitigation if keeping current shape**
   - Add `pool_pre_ping=True` on the worker engine (helps detect stale connections, does not fully fix loop mismatch).
   - Still prefer NullPool or dispose for correctness.

### 7.2 Required — narrow AsyncSession scope

Restructure `ingestion_tasks.py` / `IngestionService.process_stored_files()` so DB access uses a **short-lived** session:

```
async with AsyncSessionLocal() as db:
    session = await repo.get_user_session(...)
# session closed — connection released BEFORE sync ingestion

# sync/async ingestion (MinIO, load, split, Ollama, Qdrant)
ingestor.build_retriever_from_paths(...)

# Redis only — no AsyncSession needed
session_repository.create(...)
```

Database connectivity should not span the Ollama/Qdrant pipeline.

### 7.3 Cleanup

- Remove or fix `build_ingestion_service_for_worker()` — must use `async with`, not bare `async_session_maker()`.
- Align `ingestion_tasks.py` with `chat_tasks.py` session factory (single worker engine module).
- Consider unifying the two duplicate engines (`auth/database.py` vs `worker/db.py`) with clear **web vs worker** configuration.

### 7.4 Optional hardening

- Run blocking ingestion (`build_retriever_from_paths`, MinIO `fget_object`) in `asyncio.to_thread()` so the event loop stays responsive during the DB phase’s cleanup.
- Add explicit logging around session enter/exit in the worker to confirm one checkout/checkin per task.
- Review Celery retry: ensure failed tasks dispose engine or use NullPool before retry re-enters `asyncio.run()`.

---

## 8. Files Inspected

| File | Role |
|---|---|
| `backend/app/worker/tasks/ingestion_tasks.py` | Celery entry, session creation, `asyncio.run()` |
| `backend/app/services/ingestion_service.py` | Orchestrates DB + MinIO + sync ingestor |
| `backend/app/repositories/sqlalchemy_chat_session_repository.py` | `get_user_session()` → `db.execute()` |
| `backend/app/auth/database.py` | Global engine + `async_session_maker` (used by worker) |
| `backend/app/worker/db.py` | Separate worker engine (chat tasks only) |
| `backend/app/core/container/repositories.py` | `@lru_cache` factories, FastAPI Depends repos |
| `backend/app/core/container/services.py` | FastAPI service wiring |
| `backend/app/core/container/worker.py` | Unused broken worker factory |
| `backend/app/worker/tasks/chat_tasks.py` | Reference pattern (separate engine, same `asyncio.run` issue) |

---

## 9. Verification Checklist (for when fixes are implemented)

- [ ] Run two ingestion tasks sequentially in one worker process — second task succeeds
- [ ] Force a Celery retry — retry attempt succeeds on first DB call
- [ ] Confirm no DB connection held during Ollama embedding (pool metrics / `pg_stat_activity`)
- [ ] FastAPI request-path sessions unaffected
- [ ] `chat_tasks` persist path still works with unified worker DB config
