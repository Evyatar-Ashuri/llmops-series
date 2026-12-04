# Frontend

## Layout and Responsibilities

| Path | Responsibility |
|---|---|
| `frontend/src/main.tsx` | StrictMode root and global CSS |
| `App.tsx` | Error boundary, QueryClientProvider, RouterProvider |
| `routes/index.tsx` | Browser routing and public/protected route groups |
| `pages/` | Login, chat workspace, 404 |
| `components/layout/` | Public/protected shells and authenticated app header |
| `components/chat/` | Message list/bubbles, composer, empty state |
| `components/session/` | Session creation/sidebar/deletion confirmation |
| `components/upload/` | Dropzone, upload UI, polling status list |
| `components/ui/` | Reusable avatar, spinner, error, empty-state primitives |
| `api/` | Typed native-fetch API wrappers |
| `hooks/` | React Query query/mutation orchestration |
| `stores/` | Zustand auth, chat, upload, and UI state |
| `lib/` | query keys/client, validation, stable selector values, session labels |
| `types/api.ts` | API contract types matching backend serialization |

## Routing

| Route | Guard | Component / behavior |
|---|---|---|
| `/login` | Public | `LoginPage` checks current auth then offers Google sign-in |
| `/` | Protected layout | redirects to `/chat` |
| `/chat` | Protected | empty workspace and create-session prompt |
| `/chat/:sessionId` | Protected | active session's sidebar, chat, and documents panels |
| `/settings` | Protected | placeholder only (`Phase 1+`) |
| `*` | None | 404 page |

`ProtectedLayout` calls `useCurrentUser()`: loading shows a full-page spinner; a missing/invalid user navigates to `/login`; otherwise it renders the header and outlet.

## State and Server Communication

| Concern | Mechanism |
|---|---|
| Server cache | TanStack Query: auth (5 min), sessions (30 s), messages/documents (10–30 s) |
| Client workspace state | Zustand `chatStore` and `uploadStore` |
| Auth snapshot | Zustand `authStore`; HttpOnly cookie remains authoritative |
| UI preferences | Zustand `uiStore`; theme string is stored in `localStorage` but no theme application is implemented |
| HTTP | `apiFetch` sends cookies, JSON headers when appropriate, parses error `detail`, clears auth on 401 |

Session data is hydrated from `GET /sessions`; selecting a session fetches durable messages and document object metadata. Local message state supplies optimistic user/assistant bubbles while server persistence happens in a background task.

The frontend's `useIngestionStatus` polls every two seconds only while local files are `uploaded` or `processing`. It maps backend `processing`, `ready`, and `failed` into all non-error file entries for the session; the backend exposes session-level, not per-file, ingestion status.

## Authentication Flow

```mermaid
sequenceDiagram
  participant U as User
  participant SPA as React SPA
  participant API as FastAPI
  participant G as Google
  U->>SPA: Open /login
  SPA->>API: Navigate to /auth/google/authorize
  API->>G: Redirect with backend callback URI
  G->>API: GET /auth/google/callback
  API->>API: Set HttpOnly rag_auth cookie
  API-->>SPA: 302 FRONTEND_URL/chat
  SPA->>API: GET /auth/google/me (credentials included)
```

Development Vite proxies `/auth`, `/users`, `/sessions`, `/upload`, `/health`, and POST `/chat` to port 8000. GET `/chat` is intentionally served as the SPA fallback to avoid colliding with the backend's POST-only chat endpoint.

## UI Behaviors

- A new chat calls `POST /sessions`, updates stores, invalidates session list data, and navigates to `/chat/:id`.
- Upload selection has the same type/size validation as the API, then sends multipart `session_id` and repeated `files` fields.
- Sending a message adds a pending local user bubble; success marks it sent and appends the assistant answer; failure marks the last user bubble failed.
- Deleting a session displays a confirmation dialog, calls the API, clears local/query state, and selects another session or `/chat`.
- `ErrorBoundary` catches render failures and reloads `/chat` on recovery.

## Styling and Quality Controls

Tailwind CSS is imported through `@tailwindcss/vite`; components use utility classes and dark slate/sky visual styling. TypeScript uses strict practical compiler checks (`noUnusedLocals`, `noUnusedParameters`, no emit). ESLint enables recommended JavaScript, TypeScript, React Hooks, and React Refresh rules. No frontend test framework or test files are configured.
