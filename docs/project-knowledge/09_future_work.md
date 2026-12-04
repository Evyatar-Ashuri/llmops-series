# Future Work

## Confirmed TODOs and Planned Work

These items are explicitly named in repository documentation or present as placeholders.

| Item | Evidence |
|---|---|
| Per-document deletion API and file-level Qdrant metadata | `docs/conversational-rag-architecture.md` follow-up recommendations |
| Update/archive obsolete notebook material | same document; the notebooks are currently deleted from the working tree but historical docs refer to them |
| Remove historical worker `data/` directories | same document; a legacy PDF directory currently exists under `backend/data/` |
| WebSocket ingestion updates instead of polling | same document |
| Remove deprecated Jinja routes/static mount/templates | `docs/spa-migration.md` Future Cleanup |
| Tighten CORS to the SPA origin | `docs/spa-migration.md` Future Cleanup |
| Add production frontend Docker/nginx setup | `docs/frontend-architecture.md` roadmap/production topology |
| Implement settings page | current `/settings` route renders `RoutePlaceholder` |

## Likely Improvements

These are evidence-based observations rather than committed work items.

| Improvement | Basis |
|---|---|
| Align upload validation with actual loaders | Eight types are accepted but only PDF/DOCX/TXT load |
| Make external hosts/configuration truly environment-driven | several Compose variables are not consumed; Redis/MinIO names are hard-coded; YAML contains Docker-specific Ollama/Qdrant hosts |
| Add readiness checks and run migrations during deployment | Compose only waits for started containers and does not migrate automatically |
| Add automated tests | no test suite/configuration exists |
| Add observability/metrics around ingest/retrieval/tasks | Flower and logs exist, but no application metrics/tracing are configured |
| Consider endpoint namespace separation | SPA and API both use `/chat`; Vite needs special bypass logic |
| Add session rename/editing UI/API if desired | titles are generated `New Chat N`; no rename endpoint is present |

## Technical Debt and Risks

| Item | Current evidence / impact |
|---|---|
| Long worker DB session | ingestion keeps `AsyncSessionLocal` open across MinIO and synchronous embedding/indexing; older root-cause analysis recommends narrowing it |
| Blocking calls in async methods | MinIO/Redis SDK methods are synchronous inside async adapter methods |
| Cross-store deletion is non-transactional | MinIO/Qdrant/Redis cleanup can succeed before PostgreSQL cleanup fails |
| Duplicate dependency declarations | `pyproject.toml` and `requirements.txt` differ; only the latter drives the Docker build |
| Unused/unsafe worker factory | `build_ingestion_service_for_worker()` creates an uncontext-managed session and is not used |
| Legacy UI retained | Jinja pages and vanilla script are still mounted and can diverge from the SPA |
| Development-oriented security/deploy config | permissive CORS, reload/bind mounts, default MinIO/RabbitMQ credentials, mutable `latest` images |
| Evaluation configuration drift | `run_evaluations.py` uses LangSmith/Google Gemini dependencies that are absent from `requirements.txt` though some are in `pyproject.toml`; its default corpus path may be absent |
| Per-session indexing only | file key is not added to chunk metadata, so granular vector removal is unavailable |

The repository contains historical reports with claims that no longer match current code (notably worker DB wiring and session APIs). Future work should use source code as the operational baseline and update those reports when implementing changes.
