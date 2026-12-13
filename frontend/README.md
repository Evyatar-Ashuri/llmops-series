# Frontend

React single-page application for LLMOps Series. It covers Google sign-in, chat sessions, document upload, and the conversation view. The API, workers, and data services are described in the root [README](../README.md).

## Stack

- React 19
- TypeScript
- Vite 8
- Tailwind CSS 4
- React Router
- TanStack Query
- Zustand

## Local development

From `frontend/`:

```bash
npm install
npm run dev
```

Open http://localhost:5173.

Vite proxies `/auth`, `/users`, `/sessions`, `/upload`, `/health`, and `/chat` to `VITE_PROXY_TARGET`. When that variable is unset, the target is `http://localhost:8000`. `VITE_API_BASE_URL` stays empty so the browser calls the SPA origin. `VITE_OAUTH_LOGIN_URL` defaults to `/auth/google/authorize`.

## Docker Compose

From the repository root, `docker compose up -d --build` starts the `frontend` service and publishes it at http://localhost:5173. Compose sets `VITE_PROXY_TARGET=http://app:8000`, which is the API service name on the Compose network. No frontend env file is required for that workflow.

Setup for Ollama, Google OAuth, and the root `.env` file is in the root [README](../README.md). Frontend design notes are in [`docs/project-knowledge/04_frontend.md`](../docs/project-knowledge/04_frontend.md).

## Other commands

```bash
npm run build
npm run lint
npm run preview
```
