# Frontend Architecture — LLMOps Series

> **Source:** Derived from backend analysis (`backend/app/`, FastAPI routes, auth, RAG pipeline).  
> Companion doc: `docs/restructure-plan.md` (monorepo layout).

---

## 1. Executive Summary

The LLMOps Series backend is a **multi-document conversational RAG portal**. Authenticated users create chat sessions, upload documents (processed asynchronously via Celery), and ask questions answered by a retrieval-augmented LLM pipeline backed by Qdrant, Redis, MinIO, and PostgreSQL.

The new frontend replaces the legacy Jinja2 pages (`backend/templates/`) and vanilla JS (`backend/static/app.js`) with a **React + TypeScript + Vite SPA** that consumes the existing REST API.

### Target Stack

| Layer | Technology |
|---|---|
| Build tool | Vite |
| UI framework | React 18+ / TypeScript |
| Routing | React Router v6 |
| Server state | TanStack React Query v5 |
| Client state | Zustand |
| Styling | Tailwind CSS |
| HTTP | Native `fetch` (wrapped in a typed API client) |

### Development Topology

```
Browser (localhost:5173)              Backend (localhost:8000)
        │                                        │
        │  /auth, /sessions, /upload, /chat    │
        │  ── Vite dev proxy ─────────────────► │  FastAPI
        │  credentials: "include"              │  HttpOnly cookie: rag_auth
        └──────────────────────────────────────┘
```

In production, a reverse proxy (nginx) serves the SPA and forwards API paths to the backend, or the backend serves the built static assets.

---

## 2. Application Sitemap

### Proposed Routes

```
/                           → Redirect to /chat (authenticated) or /login
/login                      → Public — Google OAuth entry
/chat                       → Protected — Workspace without active session
/chat/:sessionId            → Protected — Session-scoped chat + upload
/settings                   → Protected — User profile (Phase 2)
/404                        → Not found
```

### Route Map

| Path | Page Component | Auth | Purpose |
|---|---|---|---|
| `/login` | `LoginPage` | Public | Google OAuth sign-in |
| `/chat` | `ChatPage` | Protected | Main workspace; empty state when no session |
| `/chat/:sessionId` | `ChatPage` | Protected | Chat + document upload for a specific session |
| `/settings` | `SettingsPage` | Protected | Profile view/edit (Phase 2) |
| `/` | — | — | `<Navigate to="/chat" replace />` |
| `*` | `NotFoundPage` | Public | 404 |

### Legacy Backend Pages (to deprecate)

| Backend route | Current behavior | SPA replacement |
|---|---|---|
| `GET /` | Jinja `index.html` or redirect to `/login` | `/chat` |
| `GET /login` | Jinja `login.html` | `/login` |
| `GET /portal` | Same as `/` | `/chat` |

During migration both UIs can coexist on separate ports.

---

## 3. Pages & User Flows

### 3.1 Login Page (`/login`)

**Purpose:** Single entry point for Google OAuth authentication.

**UI elements:**
- Application title and short description
- "Continue with Google" button → full-page redirect to `GET /auth/google/authorize`
- Loading state while redirecting

**Flow:**

```mermaid
sequenceDiagram
    actor U as User
    participant FE as React SPA
    participant BE as FastAPI
    participant G as Google

    U->>FE: Click "Continue with Google"
    FE->>BE: GET /auth/google/authorize (full navigation)
    BE->>G: OAuth consent screen
    G->>BE: GET /auth/google/callback?code&state
    BE->>BE: Create/link user, set rag_auth cookie
    BE->>FE: 302 redirect (currently "/" — must become SPA URL)
    FE->>BE: GET /auth/google/me (cookie included)
    BE-->>FE: UserRead
    FE->>FE: Navigate to /chat
```

**Post-login:** `useCurrentUser` succeeds → Zustand `setUser` → redirect to `/chat`.

**Backend coordination required:** OAuth callback currently redirects to `/` (backend root). For SPA dev, configure redirect to `http://localhost:5173/chat` via a new `FRONTEND_URL` env variable.

---

### 3.2 Chat Workspace (`/chat`, `/chat/:sessionId`)

**Purpose:** Primary application surface — session management, document upload, RAG chat.

**Layout (desktop):**

```
┌─────────────────────────────────────────────────────────────┐
│  Header: Logo | Session indicator | User avatar | Logout    │
├──────────────┬──────────────────────────┬───────────────────┤
│  Sidebar     │  Chat Area               │  Upload Panel     │
│  ─────────   │  ──────────              │  ────────────     │
│  [+ New Chat]│  Message list (scroll)   │  Dropzone         │
│  Session list│  Chat input + Send       │  File list        │
│  (Phase 2)   │  Loading / typing state  │  Upload status    │
└──────────────┴──────────────────────────┴───────────────────┘
```

**Happy-path user flow:**

1. User opens `/chat` → auth guard validates session via `GET /auth/google/me`
2. User clicks **New Chat** → `POST /sessions` → receive `{ id, title, created_at, updated_at }`
3. Navigate to `/chat/:sessionId`; store active session in Zustand + URL
4. User uploads PDF/DOCX/etc. → `POST /upload` (multipart) → `{ status: "processing", file_keys, message }`
5. Background Celery ingests documents into Qdrant (no polling endpoint today)
6. User sends message → `POST /chat` → `{ answer }` → append to message list

**Validation rules (mirror backend):**

| Rule | Value |
|---|---|
| Supported extensions | `.pdf`, `.docx`, `.txt`, `.pptx`, `.md`, `.csv`, `.xlsx`, `.xls` |
| Max file size | 25 MB per file |
| Session required | Upload and chat both require an active `session_id` |
| Message | Non-empty string (backend strips whitespace) |

**Empty states:**

| Condition | Message |
|---|---|
| No active session | "Create a new chat to get started" |
| Session active, no messages | "Upload documents and ask a question" |
| Upload attempted without session | "Create a session first" |

**Error states:**

| Condition | UX |
|---|---|
| 401 Unauthorized | Clear auth → redirect `/login` |
| 400 `DocumentPortalException` | Toast with `detail` from response body |
| Invalid file type / size | Client-side validation + server error toast |
| Chat before ingestion completes | Backend may return empty/poor answers — show guidance toast |

---

### 3.3 Settings Page (`/settings`) — Phase 2

**Purpose:** Display and update user profile via `GET /users/me` and `PATCH /users/me`.

Not present in the legacy UI; deferred until MVP chat parity is complete.

---

## 4. API Layer

### 4.1 Design Principles

- All authenticated requests use `credentials: "include"` to send the HttpOnly `rag_auth` cookie
- Never store JWT tokens in `localStorage` or `sessionStorage`
- Centralized `apiFetch` wrapper handles JSON parsing, error normalization, and 401 interception
- TypeScript interfaces mirror Pydantic schemas in `backend/app/api/schemas/` and `backend/app/auth/schemas.py`

### 4.2 Environment & Proxy

| Variable | Dev example | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `""` (empty when using Vite proxy) | Prefix for API calls |
| `VITE_APP_URL` | `http://localhost:5173` | SPA origin (OAuth redirect documentation) |
| `VITE_OAUTH_LOGIN_URL` | `/auth/google/authorize` | Google login entry |

**Vite dev proxy** (conceptual — routes all backend paths):

| Proxy path | Target |
|---|---|
| `/auth` | `http://localhost:8000` |
| `/users` | `http://localhost:8000` |
| `/sessions` | `http://localhost:8000` |
| `/upload` | `http://localhost:8000` |
| `/chat` | `http://localhost:8000` |
| `/health` | `http://localhost:8000` |

### 4.3 TypeScript Types

```typescript
// types/api.ts — mirrors backend schemas

interface UserRead {
  id: string;
  email: string;
  is_active: boolean;
  is_superuser: boolean;
  is_verified: boolean;
  full_name: string | null;
  picture_url: string | null;
}

interface SessionCreateResponse {
  id: string;
  title: string | null;
  created_at: string;  // ISO datetime
  updated_at: string;
}

interface UploadResponse {
  session_id: string;
  message: string;
  file_keys: string[];
  status: string;      // defaults to "processing"
}

interface ChatRequest {
  session_id: string;
  message: string;
}

interface ChatResponse {
  answer: string;
}

interface HealthResponse {
  status: "ok";
}

interface ApiErrorBody {
  detail: string;
}
```

### 4.4 Module Structure

```
frontend/src/api/
├── client.ts           # fetch wrapper, ApiError class, 401 handler
├── auth.api.ts         # getCurrentUser, logout redirect
├── sessions.api.ts     # createSession
├── upload.api.ts       # uploadFiles (multipart)
├── chat.api.ts         # sendMessage
└── health.api.ts       # healthCheck
```

### 4.5 Endpoint Reference

#### Auth & Users

| Method | Path | Auth | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/auth/google/authorize` | — | — | 302 → Google | Full-page navigation |
| GET | `/auth/google/callback` | — | `code`, `state` (query) | 302 + Set-Cookie | Backend-handled |
| GET | `/auth/google/me` | Cookie | — | `UserRead` | Primary auth check for SPA |
| GET | `/auth/google/logout` | Cookie | — | 302, clears cookie | Full-page navigation |
| POST | `/auth/jwt/login` | — | `{ username, password }` | JWT cookie | Alternative; unused in current UI |
| POST | `/auth/register` | — | `UserCreate` | `UserRead` | Available via fastapi-users |
| GET | `/users/me` | Cookie | — | `UserRead` | Same data as `/auth/google/me` |
| PATCH | `/users/me` | Cookie | `UserUpdate` | `UserRead` | Phase 2 settings |

#### Sessions

| Method | Path | Auth | Request | Response | Notes |
|---|---|---|---|---|---|
| POST | `/sessions` | Cookie | — | `SessionCreateResponse` (201) | Creates DB row linked to user |

#### Upload

| Method | Path | Auth | Request | Response | Notes |
|---|---|---|---|---|---|
| POST | `/upload` | Cookie | `multipart/form-data`: `session_id` (UUID), `files` (array) | `UploadResponse` | Enqueues Celery ingestion |

#### Chat

| Method | Path | Auth | Request | Response | Notes |
|---|---|---|---|---|---|
| POST | `/chat` | Cookie | `{ session_id, message }` | `ChatResponse` | RAG over Qdrant; history in Redis + async PG persist |

#### Health

| Method | Path | Auth | Request | Response |
|---|---|---|---|---|
| GET | `/health` | — | — | `{ status: "ok" }` |

### 4.6 Error Handling Contract

| HTTP Status | Backend source | Frontend action |
|---|---|---|
| 401 | Missing/invalid `rag_auth` cookie | `clearAuth()` → redirect `/login` |
| 400 | Validation, `DocumentPortalException`, OAuth errors | Toast with `detail` |
| 404 | Not used on current routes | Generic not-found toast |
| 500 | Unhandled server error | Generic error toast + optional retry |
| Network failure | fetch rejected | Offline banner or retry prompt |

**Central client behavior (conceptual):**

```typescript
class ApiError extends Error {
  constructor(
    public status: number,
    public detail: string,
  ) {
    super(detail);
  }
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    credentials: "include",
    headers: { Accept: "application/json", ...init?.headers },
    ...init,
  });

  if (res.status === 401) {
    useAuthStore.getState().clearAuth();
    throw new ApiError(401, "Unauthorized");
  }

  if (!res.ok) {
    const body: ApiErrorBody = await res.json().catch(() => ({
      detail: res.statusText,
    }));
    throw new ApiError(res.status, body.detail ?? "Unknown error");
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}
```

---

## 5. React Query Integration

### 5.1 Query Key Factory

```typescript
// lib/queryKeys.ts
export const queryKeys = {
  auth: {
    me: ["auth", "me"] as const,
  },
  sessions: {
    all: ["sessions"] as const,
    detail: (id: string) => ["sessions", id] as const,
    messages: (id: string) => ["sessions", id, "messages"] as const,
  },
  health: ["health"] as const,
};
```

### 5.2 Global Configuration

| Option | Value | Rationale |
|---|---|---|
| `queries.retry` | 1 | Avoid hammering backend on transient failures |
| `queries.refetchOnWindowFocus` | `false` | Chat state managed locally |
| `queries.staleTime` (auth) | 5 min | User profile rarely changes |
| `mutations.retry` | 0 | Prevent duplicate uploads/messages |

### 5.3 Queries

| Hook | Query key | API call | Enabled when | Notes |
|---|---|---|---|---|
| `useCurrentUser` | `auth.me` | `GET /auth/google/me` | Inside `ProtectedLayout` | Bootstrap auth on every protected route |
| `useHealth` | `health` | `GET /health` | Dev tools / status badge | Optional |

### 5.4 Mutations

| Hook | API | Optimistic update | onSuccess | onError |
|---|---|---|---|---|
| `useCreateSession` | `POST /sessions` | Disable button | Navigate `/chat/:id`, set Zustand | Toast error |
| `useUploadFiles` | `POST /upload` | Add files to upload store as "uploading" | Mark "processing", toast success | Mark "error", toast detail |
| `useSendMessage` | `POST /chat` | Append user message to chat store | Append assistant message | Remove failed user message, toast |
| `useLogout` | Navigate to `/auth/google/logout` | — | Clear all stores | — |

### 5.5 Chat Mutation Pattern

Chat messages are **not returned by a list endpoint**; the mutation drives UI updates via Zustand:

```typescript
// Conceptual useSendMessage
useMutation({
  mutationFn: (payload: ChatRequest) => chatApi.sendMessage(payload),

  onMutate: (payload) => {
    chatStore.getState().appendMessage(payload.session_id, {
      role: "user",
      content: payload.message,
      status: "pending",
    });
  },

  onSuccess: (data, variables) => {
    chatStore.getState().appendMessage(variables.session_id, {
      role: "assistant",
      content: data.answer,
      status: "sent",
    });
    chatStore.getState().markLastUserMessageSent(variables.session_id);
  },

  onError: (_err, variables) => {
    chatStore.getState().markLastUserMessageError(variables.session_id);
  },
});
```

### 5.6 Hook File Mapping

```
frontend/src/hooks/
├── useCurrentUser.ts
├── useCreateSession.ts
├── useUploadFiles.ts
├── useSendMessage.ts
└── useLogout.ts
```

Each hook wraps a React Query `useQuery` or `useMutation` and delegates domain state to Zustand where appropriate.

---

## 6. Zustand Stores

### 6.1 Store Overview

| Store | Responsibility | Persistence |
|---|---|---|
| `useAuthStore` | Auth flag + user snapshot synced from React Query | None (cookie is source of truth) |
| `useChatStore` | Active session ID, in-memory messages per session | None (lost on refresh until backend adds history API) |
| `useUploadStore` | Per-session upload queue and processing status | None |
| `useUIStore` | Sidebar visibility, theme preference, toast queue | `localStorage` for theme only |

### 6.2 `useAuthStore`

```typescript
interface AuthState {
  isAuthenticated: boolean;
  user: UserRead | null;

  setUser: (user: UserRead) => void;
  clearAuth: () => void;
}
```

**Synchronization:**
- `useCurrentUser.onSuccess` → `setUser(user)`
- `useCurrentUser.onError` or API 401 → `clearAuth()`
- Do **not** persist JWT or user object to storage

### 6.3 `useChatStore`

```typescript
interface ChatMessage {
  id: string;                          // client UUID
  role: "user" | "assistant";
  content: string;
  createdAt: string;                   // ISO timestamp
  status?: "pending" | "sent" | "error";
}

interface ChatState {
  activeSessionId: string | null;
  messagesBySession: Record<string, ChatMessage[]>;

  setActiveSessionId: (id: string | null) => void;
  appendMessage: (
    sessionId: string,
    msg: Omit<ChatMessage, "id" | "createdAt">,
  ) => void;
  markLastUserMessageSent: (sessionId: string) => void;
  markLastUserMessageError: (sessionId: string) => void;
  clearSession: (sessionId: string) => void;
}
```

**Rationale:** Backend persists messages to PostgreSQL asynchronously and keeps live history in Redis, but exposes no `GET /sessions/:id/messages` endpoint. The store holds conversation state for the current browser tab session.

**URL sync:** `activeSessionId` must match `:sessionId` route param. On route change, call `setActiveSessionId`.

### 6.4 `useUploadStore`

```typescript
interface UploadFile {
  id: string;
  name: string;
  size: number;
  status: "queued" | "uploading" | "processing" | "done" | "error";
  error?: string;
}

interface UploadState {
  filesBySession: Record<string, UploadFile[]>;

  addFiles: (sessionId: string, files: File[]) => void;
  updateStatus: (
    sessionId: string,
    fileId: string,
    status: UploadFile["status"],
    error?: string,
  ) => void;
  clearSession: (sessionId: string) => void;
}
```

### 6.5 `useUIStore`

```typescript
interface UIState {
  isSidebarOpen: boolean;
  theme: "light" | "dark" | "system";

  toggleSidebar: () => void;
  setTheme: (theme: UIState["theme"]) => void;
  // Toast queue managed here or via a dedicated toast library
}
```

---

## 7. Component Hierarchy

```
App
├── QueryClientProvider
├── RouterProvider
│   │
│   ├── PublicLayout
│   │   └── LoginPage
│   │       ├── AuthHero
│   │       └── GoogleLoginButton
│   │
│   └── ProtectedLayout                    ← auth guard (useCurrentUser)
│       ├── AppHeader
│       │   ├── Logo
│       │   ├── SessionBadge               ← shows active session ID (MVP)
│       │   ├── UserMenu
│       │   │   ├── Avatar                 ← picture_url from UserRead
│       │   │   └── LogoutButton
│       │   └── MobileMenuToggle
│       │
│       └── ChatPage
│           ├── SessionSidebar
│           │   ├── NewSessionButton
│           │   └── SessionList            ← Phase 2 (no API yet)
│           │       └── SessionListItem[]
│           │
│           ├── ChatPanel
│           │   ├── ChatHeader
│           │   ├── MessageList
│           │   │   └── MessageBubble[]    ← role: user | assistant
│           │   ├── ChatEmptyState
│           │   └── ChatInput
│           │       ├── TextArea
│           │       └── SendButton
│           │
│           └── UploadPanel
│               ├── FileDropzone
│               ├── SupportedFormatsHint
│               ├── UploadProgressList
│               └── UploadedFileChip[]
│
├── ToastContainer                         ← global notifications
└── ErrorBoundary                          ← route-level fallback
```

### Component Responsibilities

| Component | Inputs / triggers | Behavior |
|---|---|---|
| `ProtectedLayout` | — | Runs `useCurrentUser`; spinner while loading; redirect on error |
| `GoogleLoginButton` | — | `window.location.href = "/auth/google/authorize"` |
| `LogoutButton` | — | Full navigation to `/auth/google/logout` |
| `NewSessionButton` | — | Calls `useCreateSession`; disabled while pending |
| `FileDropzone` | `sessionId: string` | Client-side ext/size validation; triggers upload mutation |
| `MessageBubble` | `role`, `content`, `status` | RTL-aware text; pending state shows skeleton |
| `ChatInput` | `sessionId`, `disabled` | Enter sends; Shift+Enter newline; disabled without session |
| `SessionBadge` | `sessionId` | Displays truncated UUID (MVP parity with legacy UI) |

### Shared UI Primitives (`components/ui/`)

| Component | Usage |
|---|---|
| `Button` | Primary/secondary/ghost variants |
| `Input` | Form fields (settings page) |
| `TextArea` | Chat input |
| `Avatar` | User profile image with fallback initials |
| `Spinner` | Loading states |
| `Toast` | Error/success notifications |
| `EmptyState` | No session / no messages |
| `ErrorMessage` | Inline form errors |

---

## 8. Authentication Flow

### 8.1 Mechanism (backend)

| Aspect | Detail |
|---|---|
| Transport | HttpOnly cookie `rag_auth` |
| Strategy | `CookieTransport` + `JWTStrategy` (fastapi-users) |
| Lifetime | 24 hours (`lifetime_seconds=86400`) |
| SameSite | `lax` |
| Secure flag | `true` when `ENV=production` |
| Primary login | Google OAuth (`/auth/google/*`) |
| Fallback | Email/password via `POST /auth/jwt/login` |

### 8.2 SPA Auth Bootstrap

```mermaid
sequenceDiagram
    participant SPA as React App
    participant RQ as React Query
    participant BE as FastAPI

    SPA->>RQ: useCurrentUser (ProtectedLayout mount)
    RQ->>BE: GET /auth/google/me
    alt Cookie valid
        BE-->>RQ: UserRead
        RQ-->>SPA: Render protected routes
    else Cookie missing/invalid
        BE-->>RQ: 401
        RQ-->>SPA: Navigate to /login
    end
```

### 8.3 Protected Route Guard (conceptual)

```typescript
function ProtectedLayout() {
  const { data: user, isLoading, isError } = useCurrentUser();

  if (isLoading) return <FullPageSpinner />;
  if (isError || !user) return <Navigate to="/login" replace />;

  useAuthStore.getState().setUser(user);
  return <Outlet context={{ user }} />;
}
```

### 8.4 Logout Flow

1. User clicks Logout
2. `window.location.href = "/auth/google/logout"` (must be full navigation — backend clears cookie via `Set-Cookie`)
3. Backend redirects to `/login` (currently backend Jinja page — configure to SPA `/login` in production)

### 8.5 CORS & Cookie Requirements

| Environment | Requirement |
|---|---|
| Development | Vite proxy avoids cross-origin cookie issues; alternatively CORS with `allow_credentials=True` (already configured in backend) |
| Production | Shared parent domain or reverse proxy on same origin; `cookie_secure=True` |
| OAuth callback | Must redirect to SPA origin (`FRONTEND_URL`), not backend `/` |
| Google redirect URI | Currently hardcoded `http://localhost:8000/auth/google/callback` — must become env-driven for staging/production |

---

## 9. Folder Structure

```
frontend/
├── public/
│   └── favicon.ico
├── src/
│   ├── api/
│   │   ├── client.ts
│   │   ├── auth.api.ts
│   │   ├── sessions.api.ts
│   │   ├── upload.api.ts
│   │   ├── chat.api.ts
│   │   └── health.api.ts
│   ├── components/
│   │   ├── ui/
│   │   ├── layout/
│   │   │   ├── AppHeader.tsx
│   │   │   ├── ProtectedLayout.tsx
│   │   │   └── PublicLayout.tsx
│   │   ├── auth/
│   │   │   └── GoogleLoginButton.tsx
│   │   ├── chat/
│   │   │   ├── ChatPanel.tsx
│   │   │   ├── ChatInput.tsx
│   │   │   ├── MessageList.tsx
│   │   │   └── MessageBubble.tsx
│   │   ├── session/
│   │   │   ├── SessionSidebar.tsx
│   │   │   └── NewSessionButton.tsx
│   │   └── upload/
│   │       ├── UploadPanel.tsx
│   │       ├── FileDropzone.tsx
│   │       └── UploadProgressList.tsx
│   ├── hooks/
│   │   ├── useCurrentUser.ts
│   │   ├── useCreateSession.ts
│   │   ├── useUploadFiles.ts
│   │   ├── useSendMessage.ts
│   │   └── useLogout.ts
│   ├── lib/
│   │   ├── queryKeys.ts
│   │   └── constants.ts              # SUPPORTED_EXTENSIONS, MAX_FILE_SIZE
│   ├── pages/
│   │   ├── LoginPage.tsx
│   │   ├── ChatPage.tsx
│   │   ├── SettingsPage.tsx          # Phase 2
│   │   └── NotFoundPage.tsx
│   ├── routes/
│   │   └── index.tsx                 # createBrowserRouter
│   ├── stores/
│   │   ├── authStore.ts
│   │   ├── chatStore.ts
│   │   ├── uploadStore.ts
│   │   └── uiStore.ts
│   ├── types/
│   │   └── api.ts
│   ├── App.tsx
│   ├── main.tsx
│   └── index.css                     # Tailwind directives
├── .env.example
├── index.html
├── package.json
├── postcss.config.js
├── tailwind.config.js
├── tsconfig.json
├── tsconfig.app.json
└── vite.config.ts
```

---

## 10. Backend Gaps & Frontend Workarounds

| Gap | Impact on frontend | MVP workaround | Backend follow-up |
|---|---|---|---|
| No `GET /sessions` | Cannot list past sessions in sidebar | Track sessions in Zustand + URL only | Add list endpoint filtered by `user_id` |
| No `GET /sessions/:id/messages` | History lost on page refresh | In-memory Zustand store per tab | Expose messages from PostgreSQL |
| No ingestion status API | Upload returns `processing` with no feedback | Toast + brief "wait before chatting" hint | WebSocket or polling endpoint |
| OAuth callback → `/` | Post-login lands on backend, not SPA | Manual navigate or backend `FRONTEND_URL` env | Configurable redirect in `auth.py` |
| OAuth URLs hardcoded to `localhost:8000` | Breaks in staging/production | Document env requirements | `GOOGLE_REDIRECT_URI` env var |
| Logout redirect → `/login` (backend) | Lands on Jinja page during migration | Acceptable during coexistence | Redirect to SPA `/login` |
| Jinja pages still active | Route conflicts if SPA served from same host | Separate ports in dev | Remove `pages` router in Phase 5 |
| No session title editing | Sidebar shows UUID only | Truncate UUID display | `PATCH /sessions/:id` |

---

## 11. Non-Functional Requirements

| Area | Requirement |
|---|---|
| Accessibility | Keyboard navigation; ARIA labels on chat input and dropzone; focus returns to input after send |
| RTL | `dir="auto"` on message content; Tailwind logical properties (`ms-`, `me-`, `ps-`, `pe-`) |
| Loading states | Full-page spinner during auth bootstrap; disabled send/upload buttons during mutations |
| Responsive | Sidebar collapses to drawer below `md` breakpoint |
| Security | HttpOnly cookie only; no token in JS-accessible storage; sanitize rendered markdown if added later |
| Performance | Virtualize `MessageList` when > 100 messages (Phase 3+) |

---

## 12. Implementation Roadmap

### Phase 0 — Scaffold (1–2 days)

- [ ] Initialize Vite React-TS project in `frontend/`
- [ ] Install Tailwind CSS, React Router, TanStack Query, Zustand
- [ ] Configure Vite proxy and `.env.example`
- [ ] Create folder structure (Section 9)
- [ ] Implement `api/client.ts` with typed error handling
- [ ] Wire `QueryClientProvider` and router shell

### Phase 1 — Auth & Application Shell (2–3 days)

- [ ] `LoginPage` with Google OAuth redirect button
- [ ] `ProtectedLayout` with `useCurrentUser` auth guard
- [ ] `AppHeader` with user avatar and logout
- [ ] Route definitions including 404
- [ ] Global toast notification system
- [ ] **Backend coordination:** add `FRONTEND_URL` for OAuth callback redirect

### Phase 2 — Core Workspace (3–5 days)

- [ ] `NewSessionButton` + `useCreateSession` mutation
- [ ] URL synchronization: `/chat/:sessionId`
- [ ] `UploadPanel` with client-side file validation
- [ ] `useUploadFiles` multipart mutation
- [ ] `ChatPanel` with `useSendMessage`
- [ ] Zustand chat + upload stores
- [ ] Empty and error states
- [ ] Feature parity with `backend/static/app.js`

### Phase 3 — UX Polish (2–3 days)

- [ ] Responsive layout; mobile sidebar drawer
- [ ] Upload progress indicators per file
- [ ] Message timestamps
- [ ] Keyboard shortcuts (Enter to send, Escape to clear)
- [ ] RTL support audit
- [ ] Dark mode via `useUIStore` + Tailwind `dark:` classes

### Phase 4 — Backend-Dependent Features (blocked on API)

- [ ] Session list sidebar (`GET /sessions`)
- [ ] Message history restore on page load (`GET /sessions/:id/messages`)
- [ ] Ingestion completion polling or WebSocket
- [ ] Session rename (`PATCH /sessions/:id`)
- [ ] `SettingsPage` with `PATCH /users/me`

### Phase 5 — Production Hardening

- [ ] Multi-stage Docker build for frontend (nginx serves SPA)
- [ ] Add `frontend` service to root `docker-compose.yml`
- [ ] nginx config: SPA fallback + API proxy to `app:8000`
- [ ] E2E tests with Playwright (login → upload → chat)
- [ ] Deprecate backend `pages` routes and legacy `static/`

---

## 13. Docker Integration Plan (Future)

```yaml
# Conceptual addition to docker-compose.yml
frontend:
  build:
    context: ./frontend
    dockerfile: Dockerfile
  ports:
    - "5173:80"
  depends_on:
    - app
  environment:
    - VITE_API_BASE_URL=   # empty — nginx proxies API
```

**Production nginx routing:**

| Path | Handler |
|---|---|
| `/` | SPA static files (`try_files $uri /index.html`) |
| `/auth`, `/users`, `/sessions`, `/upload`, `/chat`, `/health` | Proxy to `http://app:8000` |

---

## 14. Testing Strategy

| Layer | Tool | Scope |
|---|---|---|
| Unit | Vitest | API client, Zustand stores, validation utils |
| Component | React Testing Library | ChatInput, FileDropzone, MessageBubble |
| Integration | MSW (Mock Service Worker) | Hook tests with mocked API |
| E2E | Playwright | Full flows against `docker compose up` |

**Critical E2E scenarios:**

1. Unauthenticated visit to `/chat` → redirect to `/login`
2. OAuth login (or cookie injection in test) → lands on `/chat`
3. Create session → URL updates to `/chat/:sessionId`
4. Upload valid PDF → success toast, file appears in list
5. Upload invalid file type → client-side error before request
6. Send chat message → user + assistant bubbles rendered
7. Logout → cookie cleared, redirected to login

---

## 15. Migration from Legacy UI

| Legacy asset | React equivalent |
|---|---|
| `templates/login.html` Google link | `LoginPage` + `GoogleLoginButton` |
| `templates/index.html` session panel | `ChatPage` + route param |
| `static/app.js` `createSession()` | `useCreateSession` |
| `static/app.js` upload form | `UploadPanel` + `useUploadFiles` |
| `static/app.js` chat form | `ChatPanel` + `useSendMessage` |
| `/auth/google/logout` anchor | `LogoutButton` full navigation |

**Coexistence strategy:** Legacy UI on port 8000; SPA on port 5173 with Vite proxy until Phase 5 removes Jinja routes.

---

## Appendix A — Supported Upload Formats

```
.pdf  .docx  .txt  .pptx  .md  .csv  .xlsx  .xls
Maximum: 25 MB per file
Multiple files per request supported
```

## Appendix B — Related Documents

| Document | Description |
|---|---|
| `docs/restructure-plan.md` | Monorepo layout (`backend/`, `frontend/`, `docs/`) |
| `README.md` | Docker and local development instructions |
| `backend/migrate.md` | Alembic migration commands |
