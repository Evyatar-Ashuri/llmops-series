# API Reference

All application endpoints are registered without an `/api` prefix. Unless otherwise noted, authenticated endpoints require the `rag_auth` HttpOnly JWT cookie and use `current_active_user`.

## Application Endpoints

| Method/path | Purpose | Request | Response | Auth | Implementation |
|---|---|---|---|---|---|
| `GET /health` | Liveness response | none | `{"status":"ok"}` | No | `backend/app/api/routes/health.py` |
| `POST /sessions` | Create a user-owned session | none | `201` session ID/title/timestamps | Yes | `.../routes/sessions.py:create_session` |
| `GET /sessions` | List the caller's sessions | none | sessions with status, readiness, document count | Yes | `.../routes/sessions.py:list_sessions` |
| `GET /sessions/{session_id}/messages` | Restore up to 100 durable messages | UUID path parameter | session ID plus ordered messages | Yes | `.../routes/sessions.py:get_session_messages` |
| `GET /sessions/{session_id}/documents` | List MinIO objects in the session prefix | UUID path parameter | session ID plus `{file_key,name}` | Yes | `.../routes/sessions.py:get_session_documents` |
| `GET /sessions/{session_id}/ingestion-status` | Read session-level ingestion status | UUID path parameter | session ID, `idle|processing|ready|failed`, readiness boolean | Yes | `.../routes/sessions.py:get_ingestion_status` |
| `DELETE /sessions/{session_id}` | Permanently delete a session and associated resources | UUID path parameter | `204 No Content` | Yes; owner only | `.../routes/sessions.py:delete_session` |
| `POST /upload` | Store files and enqueue ingestion | multipart: UUID `session_id`, repeated `files` | session ID, message, MinIO keys, `processing` | Yes | `backend/app/api/routes/upload.py` |
| `POST /chat` | Answer a session-scoped question | JSON `{"session_id": "string", "message": "string"}` | `{"answer":"string"}` | Yes | `backend/app/api/routes/chat.py` |

`POST /upload` declares accepted extensions `.pdf`, `.docx`, `.txt`, `.pptx`, `.md`, `.csv`, `.xlsx`, `.xls`; each must be <= 25 MiB. See the loader restriction in `05_rag_pipeline.md`.

## Google OAuth and Session Endpoints

| Method/path | Purpose | Request/response | Auth | Implementation |
|---|---|---|---|---|
| `GET /auth/google/authorize` | Begin Google OAuth | redirects to Google with signed, 10-minute state | No | `backend/app/api/routes/auth.py` |
| `GET /auth/google/callback` | Exchange code and sign user in | query `code`, `state`; sets cookie and redirects to `FRONTEND_URL/chat` | Google callback | same |
| `GET /auth/google/logout` | Clear `rag_auth` cookie | redirects to `FRONTEND_URL/login` | No cookie requirement | same |
| `GET /auth/google/me` | Return current active user | `UserRead` | Yes | same |

## fastapi-users Generated Endpoints

`include_auth_routers()` also installs routers from fastapi-users. Their exact schema/validation behavior is owned by that dependency version, while this repository supplies the user models and manager.

| Router prefix | Generated operations | Implementation registration |
|---|---|---|
| `/auth/jwt` | `POST /login`, `POST /logout` | `fastapi_users.get_auth_router(auth_backend)` in `backend/app/api/routes/auth.py` |
| `/auth` | `POST /register` | `fastapi_users.get_register_router(UserRead, UserCreate)` |
| `/users` | Standard current-user and user-ID read/update/delete operations exposed by `get_users_router(UserRead, UserUpdate)` | same |

The repository does not define custom request/response bodies for these generated routes beyond `UserRead`, `UserCreate`, and `UserUpdate` in `backend/app/auth/schemas.py`; consult FastAPI's generated OpenAPI document at `/openapi.json` on a configured running instance for the dependency-generated operation schemas.

## Legacy Pages

| Method/path | Current status | Behavior | Implementation |
|---|---|---|---|
| `GET /` | Deprecated | legacy Jinja home; redirects to `/login` if unauthenticated | `backend/app/api/routes/pages.py` |
| `GET /login` | Deprecated | legacy Jinja login; redirects to `/` if already logged in | same |
| `GET /portal` | Deprecated | alias for legacy home | same |

## Errors

- Validation/auth failures use FastAPI/fastapi-users responses.
- Session message/document/status lookups turn a missing/foreign session into `404`.
- Session deletion differentiates `404`, `403`, and `500` (with cleanup-step detail).
- `DocumentPortalException` is globally rendered as HTTP 400 with `{"detail": ...}`; unhandled exceptions are rendered as HTTP 500 with `{"detail":"Internal Server Error"}`.
