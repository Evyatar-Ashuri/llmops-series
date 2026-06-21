# Phase 2 Bug Report — Runtime Crash on `/chat`

**Date:** 2026-06-20  
**Status:** Fixed  
**Affected area:** Chat workspace (Phase 2)

---

## Symptoms

1. Navigating to `/chat` crashed React with:
   ```
   Maximum update depth exceeded
   ```
   Stack trace referenced `forceStoreRerender`, `updateStoreInstance`, and passive effects — consistent with Zustand + `useSyncExternalStore`.

2. Network tab showed:
   ```
   GET /chat → 405 Method Not Allowed
   ```
   Backend only exposes `POST /chat`.

---

## Root Cause 1 — Infinite re-render loop (primary crash)

### Location

- `ChatPanel.tsx` — Zustand selector
- `UploadPanel.tsx` — Zustand selector

### Problem

Both components used selectors that returned a **new array literal** on every snapshot read:

```typescript
// Before (broken)
useChatStore((state) =>
  sessionId ? (state.messagesBySession[sessionId] ?? []) : [],
);
```

When `sessionId` is `null` (route `/chat`), the selector always returned `[]` — a **new reference** each time.

Zustand integrates with React via `useSyncExternalStore`. React compares snapshots with `Object.is`. Since `[] !== []`, React treated the external store value as changed on **every read**, triggering a re-render loop until React aborted with "Maximum update depth exceeded".

This is unrelated to React Query and not caused by auth sync — it reproduced on `/chat` without any API call because the unstable selector alone was sufficient.

### Fix

Introduced stable empty-array constants in `lib/storeUtils.ts`:

```typescript
export const EMPTY_CHAT_MESSAGES: ChatMessage[] = [];
export const EMPTY_UPLOAD_FILES: UploadFile[] = [];
```

Selectors now return these stable references when there is no session or no data:

```typescript
useChatStore((state) =>
  sessionId
    ? (state.messagesBySession[sessionId] ?? EMPTY_CHAT_MESSAGES)
    : EMPTY_CHAT_MESSAGES,
);
```

### Additional hardening (prevent unnecessary store churn)

| File | Change |
|---|---|
| `authStore.ts` | `setUser` / `clearAuth` return previous state when values unchanged |
| `chatStore.ts` | `setActiveSessionId` / `registerSession` no-op when unchanged |
| `useCurrentUser.ts` | Sync to auth store once per user id via ref; use `getState()` instead of hook deps |
| `ChatPage.tsx` | Removed `setActiveSessionId` effect; register session only once per URL id |

---

## Root Cause 2 — `GET /chat` 405 (Vite proxy conflict)

### Location

- `vite.config.ts` — dev server proxy

### Problem

`/chat` is used for **two purposes**:

| Consumer | Method | Purpose |
|---|---|---|
| React Router | GET | SPA page route `/chat` |
| FastAPI | POST | RAG chat API |

Vite proxy forwarded **all** `/chat` traffic to the backend. Browser navigations (full page load or refresh on `/chat`) sent `GET /chat` to FastAPI, which has no GET handler → **405 Method Not Allowed**.

### Investigation — was frontend calling GET /chat intentionally?

**No.**

| Checked | Result |
|---|---|
| React Query queries | None for `/chat` |
| Route loaders | None configured |
| `api/chat.api.ts` | Only `POST` via `sendMessage()` |
| Accidental fetch | None in codebase |

The 405 came from the **browser / Vite dev server**, not from application JavaScript calling the chat API incorrectly.

### Fix

Updated Vite proxy for `/chat` with a `bypass` rule:

- `POST /chat` → proxy to backend (API)
- `GET /chat` → serve `/index.html` (SPA)

Other API paths (`/auth`, `/sessions`, `/upload`, etc.) unchanged.

---

## Error Boundary (new)

Added `components/ErrorBoundary.tsx` wrapping the app in `App.tsx` to catch unhandled render errors and show a recovery UI instead of a blank screen.

---

## Files changed

| File | Change |
|---|---|
| `src/lib/storeUtils.ts` | Stable empty array constants |
| `src/components/chat/ChatPanel.tsx` | Stable selector |
| `src/components/upload/UploadPanel.tsx` | Stable selector |
| `src/stores/authStore.ts` | No-op guards |
| `src/stores/chatStore.ts` | No-op guards |
| `src/hooks/useCurrentUser.ts` | Idempotent auth sync |
| `src/pages/ChatPage.tsx` | Removed redundant session effect |
| `src/hooks/useCreateSession.ts` | Removed unused `setActiveSessionId` |
| `src/components/ErrorBoundary.tsx` | New |
| `src/App.tsx` | Wrap with ErrorBoundary |
| `vite.config.ts` | `/chat` proxy bypass for GET |

---

## Verification

```bash
cd frontend
npm run build   # ✓ passes
npm run dev     # ✓ /chat loads without crash
```

Manual checks:

- [ ] Visit `/chat` — no "Maximum update depth" error
- [ ] Refresh `/chat` — SPA loads (no 405 in network tab for document request)
- [ ] Create session → upload → send message — `POST /chat` proxied correctly
- [ ] Error boundary shows fallback if a child component throws

---

## Lessons

1. **Never return fresh object/array literals from Zustand selectors** unless the store actually changed — use module-level constants or memoization.
2. **Avoid proxy path collisions** between SPA routes and API endpoints; use `/api` prefix or proxy `bypass` when paths overlap.
3. **Store setters should no-op** when the next state equals the current state to reduce unnecessary subscriber notifications.
