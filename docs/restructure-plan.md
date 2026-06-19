# Repository Restructure Migration Plan

## Goal

Move all FastAPI backend assets into `backend/` while preserving behavior, imports, Docker, and migrations.

## Target Layout

```
llmops-series/
├── backend/
│   ├── app/
│   ├── migrations/
│   ├── static/
│   ├── templates/
│   ├── test/
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── alembic.ini
│   ├── run_evaluations.py
│   ├── Makefile
│   ├── migrate.md
│   └── uv.lock
├── frontend/          # placeholder (no app code yet)
├── docs/
├── docker-compose.yml
└── README.md
```

## Files to Move

| Current path | New path |
|---|---|
| `app/` | `backend/app/` |
| `migrations/` | `backend/migrations/` |
| `static/` | `backend/static/` |
| `templates/` | `backend/templates/` |
| `test/` | `backend/test/` |
| `pyproject.toml` | `backend/pyproject.toml` |
| `requirements.txt` | `backend/requirements.txt` |
| `Dockerfile` | `backend/Dockerfile` |
| `alembic.ini` | `backend/alembic.ini` |
| `run_evaluations.py` | `backend/run_evaluations.py` |
| `Makefile` | `backend/Makefile` |
| `migrate.md` | `backend/migrate.md` |
| `uv.lock` | `backend/uv.lock` |

## Files Staying at Root

| Path | Reason |
|---|---|
| `docker-compose.yml` | Orchestrates full stack |
| `README.md` | Monorepo entry point |
| `docs/` | Documentation |
| `frontend/` | Future React app |
| `notebook/` | Exploratory notebooks (not part of runtime) |
| `.env`, `.gitignore` | Environment and repo config |
| `Microservices Architecture.pdf` | Reference material |

## Python Imports — No Changes Required

All application code uses absolute imports under the `app` package (e.g. `from app.main import app`).  
After the move, `backend/` becomes the Python project root; `app.*` imports remain valid when:

- Running locally from `backend/`
- Running in Docker with `WORKDIR /app` and volume `./backend:/app`

## Path Resolution — Verified

| Module | Mechanism | After move |
|---|---|---|
| `app/utils/config_loader.py` | `parents[1]` → `app/` | Resolves to `backend/app/config/config.yaml` ✓ |
| `app/core/templates.py` | `parent × 3` → project root | Resolves to `backend/templates/` ✓ |
| `app/main.py` | `StaticFiles(directory="static")` | CWD `/app` or `backend/` → `backend/static/` ✓ |
| `migrations/env.py` | `from app.models.base` | Works with `prepend_sys_path = .` in `backend/alembic.ini` ✓ |
| `run_evaluations.py` | `PROJECT_ROOT = Path(__file__).parent` | Resolves to `backend/` ✓ |

## Configuration Updates

### `docker-compose.yml`

- `build.context`: `.` → `./backend`
- `volumes`: `.:/app` → `./backend:/app`
- Commands unchanged (`uvicorn app.main:app`, `celery -A app.worker.celery_app.celery_app`)

### `backend/Dockerfile`

- No logic changes; build context is now `backend/`

### `backend/pyproject.toml`

- `readme`: `"README.md"` → `"../README.md"`

### `.gitignore`

- `/data/`, `/faiss_index/` → `/backend/data/`, `/backend/faiss_index/`
- `/static/uploads/` → `/backend/static/uploads/`

### Root `README.md`

- Document monorepo layout and updated run commands

## Execution Steps

1. Create `backend/` and `frontend/` directories
2. `git mv` all backend assets listed above
3. Update `docker-compose.yml`, `.gitignore`, `pyproject.toml`, root `README.md`
4. Add `frontend/.gitkeep`
5. Verify: import `app.main`, run `alembic current` from `backend/`

## Rollback

Reverse all `git mv` operations and restore root-level config files from git history.

## Risk Assessment

| Risk | Mitigation |
|---|---|
| Docker volume mount wrong directory | Update compose to `./backend:/app` |
| Alembic cannot find `app` package | Run alembic from `backend/`; `prepend_sys_path = .` unchanged |
| Static/template 404 | Templates path auto-adjusts via `Path`; static served from CWD |
| Local dev run from wrong directory | Document `cd backend` in README |
