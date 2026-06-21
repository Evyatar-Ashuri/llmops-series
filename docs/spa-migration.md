# SPA Migration — FastAPI + Jinja → React

**Status:** In progress (Phase: OAuth redirect cutover)  
**Primary UI:** React SPA (`frontend/`, default `http://localhost:5173`)  
**Backend role:** API + OAuth cookie issuer (`backend/`, default `http://localhost:8000`)

---

## 1. Previous Flow (Legacy)

```mermaid
sequenceDiagram
    actor U as User
    participant SPA as React (5173)
    participant BE as FastAPI (8000)
    participant G as Google

    U->>SPA: Click "Continue with Google"
    SPA->>BE: GET /auth/google/authorize (via proxy)
    BE->>G: Redirect (callback = localhost:8000)
    G->>BE: GET /auth/google/callback
    BE->>BE: Set rag_auth cookie (host :8000)
    BE->>U: 302 → /  (Jinja home)
    Note over U: User lands on legacy HTML, not React
```

### Legacy page routes (`pages.py`)

| Route | Purpose | Redirects |
|---|---|---|
| `GET /` | Jinja `index.html` | → `/login` if unauthenticated |
| `GET /login` | Jinja `login.html` | → `/` if authenticated |
| `GET /portal` | Jinja `index.html` (alias) | → `/login` if unauthenticated |

### Auth redirects (`auth.py` — before migration)

| Event | Redirect target |
|---|---|
| OAuth success | `/` (Jinja home on backend) |
| Logout | `/login` (Jinja login on backend) |

### Problems

1. After OAuth, users saw **Jinja templates** instead of the React app.
2. OAuth callback URI was **hardcoded** to `http://localhost:8000/...` — not production-ready.
3. Post-login redirect pointed to backend `/` instead of the React SPA.

---

## 2. New Flow (React-first)

```mermaid
sequenceDiagram
    actor U as User
    participant SPA as React (5173)
    participant BE as FastAPI (8000)
    participant G as Google

    U->>SPA: Open /login, click Continue with Google
    SPA->>BE: GET /auth/google/authorize (Vite proxy → backend)
    BE->>G: Redirect (redirect_uri = BACKEND_URL/auth/google/callback)
    G->>BE: GET /auth/google/callback (backend only)
    BE->>BE: Exchange code, set rag_auth HttpOnly cookie
    BE->>U: 302 → FRONTEND_URL/chat
    U->>SPA: React /chat loads
    SPA->>BE: GET /auth/google/me (cookie sent via proxy or direct API)
```

**React is never the OAuth callback handler.** Google always returns to the FastAPI backend. The backend alone handles the authorization code and cookie issuance.

### Configuration

| Variable | Example (dev) | Example (prod) | Purpose |
|---|---|---|---|
| `FRONTEND_URL` | `http://localhost:5173` | `https://app.example.com` | Post-login and logout browser redirects |
| `BACKEND_URL` | `http://localhost:8000` | `https://api.example.com` | OAuth callback URI base, API origin |
| `GOOGLE_OAUTH_REDIRECT_URI` | *(optional)* | *(optional)* | Override; defaults to `{BACKEND_URL}/auth/google/callback` |

### Auth redirects (after migration)

| Event | Redirect target |
|---|---|
| OAuth success (after callback on backend) | `{FRONTEND_URL}/chat` |
| Logout | `{FRONTEND_URL}/login` |

### OAuth callback (Google → backend only)

| Step | URL |
|---|---|
| Authorize (SPA → backend → Google) | `redirect_uri={BACKEND_URL}/auth/google/callback` |
| Google callback | `{BACKEND_URL}/auth/google/callback` |
| Post-login redirect | `{FRONTEND_URL}/chat` |

### Legacy routes (kept, deprecated)

Still served for backwards compatibility when hitting **backend :8000** directly:

| Route | Status | Replacement |
|---|---|---|
| `GET /` | Deprecated | `{FRONTEND_URL}/chat` |
| `GET /login` | Deprecated | `{FRONTEND_URL}/login` |
| `GET /portal` | Deprecated | `{FRONTEND_URL}/chat` |

Internal legacy redirects (`/` ↔ `/login`) unchanged so direct backend access still works.

---

## 3. Changed Files

| File | Change |
|---|---|
| `backend/app/core/frontend_config.py` | **New** — `FRONTEND_URL`, `frontend_url()`, `google_oauth_redirect_uri()` |
| `backend/app/api/routes/auth.py` | OAuth callback + logout use `FRONTEND_URL`; OAuth URI from config |
| `backend/app/api/routes/pages.py` | Deprecation docstrings on legacy routes |
| `docker-compose.yml` | `FRONTEND_URL`, `BACKEND_URL` env for `app` service |
| `.env.example` | **New** — documents required env vars |
| `docs/spa-migration.md` | This document |

---

## 4. Google Cloud Console

Register the OAuth redirect URI on the **backend** origin only:

| Environment | Authorized redirect URI |
|---|---|
| Local dev | `http://localhost:8000/auth/google/callback` |
| Production | `https://api.example.com/auth/google/callback` *(or same host as `BACKEND_URL`)* |

Do **not** register `http://localhost:5173/auth/google/callback` — the SPA does not handle OAuth callbacks.

Must match `GOOGLE_OAUTH_REDIRECT_URI` or the default `{BACKEND_URL}/auth/google/callback`.

---

## 5. Verification Checklist

- [ ] From `http://localhost:5173/login`, click **Continue with Google**
- [ ] Google authorize URL contains `redirect_uri=http://localhost:8000/auth/google/callback`
- [ ] After Google consent, browser hits backend callback, then redirects to `http://localhost:5173/chat`
- [ ] `GET /auth/google/me` returns the authenticated user
- [ ] Refresh `/chat` in React — no 405, no crash
- [ ] Logout → lands on `http://localhost:5173/login`
- [ ] Direct `http://localhost:8000/login` still serves Jinja (legacy)
- [ ] No redirect loops between SPA and backend

---

## 6. Future Cleanup (Phase 5+)

1. **Remove `pages.py` router** and Jinja templates (`templates/`, `static/app.js`).
2. **Remove `StaticFiles` mount** from `main.py` when SPA is served separately or via nginx.
3. **Tighten CORS** — replace `allow_origins=["*"]` with `[FRONTEND_URL]`.
4. **Single-origin production** — nginx serves SPA and proxies `/auth`, `/api/*` to FastAPI; cookie `Domain` and `SameSite` review.
5. **Delete deprecated `/portal` route** (duplicate of `/`).

---

## 7. Production Topology (target)

```
https://app.example.com          → React static (nginx)
https://app.example.com/auth/*   → proxy → FastAPI
https://app.example.com/chat     → React (POST proxied to API separately)

FRONTEND_URL=https://app.example.com
BACKEND_URL=https://app.example.com   (same origin) or https://api.example.com
```

No code changes required — only environment variables and reverse-proxy rules.
