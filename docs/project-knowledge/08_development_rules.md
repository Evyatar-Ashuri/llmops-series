# Development Rules Observed in the Repository

This document records conventions evidenced by code/configuration. It does not prescribe rules that are only suggested in historical planning documents.

## Architecture and Organization

- Place HTTP concerns in `backend/app/api/routes/` and Pydantic contracts in `backend/app/api/schemas/`.
- Keep workflow/business logic in `backend/app/services/`, not route functions.
- Define service-facing repository contracts as `typing.Protocol` classes in `backend/app/domain/repositories/`; put concrete infrastructure adapters in `backend/app/repositories/`.
- Use `backend/app/core/container/` factories to wire services and repositories. Cached factories are used for Redis, MinIO, file storage, session storage, and task queues; DB-bound repositories are supplied through FastAPI `Depends`.
- Keep RAG ingestion and chat logic separate under `app/rag/document_ingestion/` and `app/rag/document_chat/`.
- Keep frontend concerns separated into `api`, `hooks`, `stores`, `components`, `pages`, `routes`, `lib`, and `types`.

## Naming and Typing

- Python classes use PascalCase and modules/functions use snake_case. Type annotations are pervasive on public methods, especially repository Protocols and service constructors.
- TypeScript components and interfaces use PascalCase; hooks use the `useX` convention; API modules use `*.api.ts`.
- API DTOs are Pydantic `BaseModel` classes; frontend request/response interfaces mirror their JSON field names (snake_case at the boundary).
- SQLAlchemy uses modern typed `Mapped[...]` and `mapped_column` declarations.

## Async and Dependency Conventions

- FastAPI endpoints that call services are `async def`; SQLAlchemy access uses `AsyncSession` and awaited repository methods.
- Worker task functions are synchronous Celery entry points that call `asyncio.run()` around an async helper and use `AsyncSessionLocal` from `app/worker/db.py`.
- Redis and MinIO adapters expose `async` methods despite calling synchronous client APIs internally; do not assume those operations are non-blocking.
- Worker database configuration uses `NullPool`; request-side database configuration uses the default SQLAlchemy pool.

## Errors and Logging

- Wrap domain/workflow failures in `DocumentPortalException` where implemented; global FastAPI handlers map it to HTTP 400 and unexpected exceptions to HTTP 500.
- Use the project `get_logger()` helper or Celery's task logger for operational logging. Existing log messages include contextual session/user counts where useful.
- Router-level deletion maps business exceptions explicitly to 404/403/500.
- The codebase also contains direct `print` calls in fastapi-users lifecycle hooks; structured logging is not universally enforced despite `structlog` being a dependency.

## Frontend State and API Rules

- Use `apiFetch` instead of raw fetch in SPA features; it includes credentials, JSON handling, error normalization, and auth clearing on 401.
- Put server queries/mutations in React Query hooks; use Zustand for client workspace state and immediate UI transitions.
- Use centralized `queryKeys` for React Query invalidation/removal.
- Do not return fresh array literals from Zustand selectors. `EMPTY_CHAT_MESSAGES` and `EMPTY_UPLOAD_FILES` are stable module-level fallbacks after a documented React external-store render loop.
- Frontend mutation retries default to zero; queries retry once and do not refetch on window focus.

## Validation, Formatting, and Testing

- The frontend has ESLint recommended configurations and TypeScript build checks; scripts are `npm run lint` and `npm run build`.
- Python dependencies are declared both in `pyproject.toml`/`uv.lock` and `requirements.txt`; Docker installs `requirements.txt`.
- Alembic migrations are the implemented database schema-change mechanism.
- No automated test files, pytest configuration, Vitest configuration, Playwright configuration, or CI workflow is present. Do not claim a test convention beyond the LangSmith evaluation script and documented manual validation.
