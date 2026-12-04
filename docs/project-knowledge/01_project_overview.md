# Project Overview

## Purpose

LLMOps Series is a full-stack, multi-document conversational RAG application. An authenticated user creates a private chat session, uploads documents, then asks questions that are answered using only retrieved content from that session's document index.

The repository is a monorepo: the FastAPI application and Celery workers live in `backend/`; the primary UI is a React SPA in `frontend/`. The backend also retains a deprecated Jinja/vanilla-JS UI for compatibility.

## Goal and Business Value

The product turns a user's uploaded documents into a session-scoped knowledge base. Its value proposition is document-grounded question answering with isolated sessions, durable conversation history, and asynchronous ingestion so uploads do not block the UI.

The repository does not state a specific industry, commercial model, or named customer segment. Based on the implemented flows, the direct users are people who need to ask questions about their own uploaded document sets.

## Major Capabilities

| Capability | Current behavior | Key implementation |
|---|---|---|
| Authentication | Google OAuth; fastapi-users also installs JWT/email-password routes | `backend/app/api/routes/auth.py` |
| Sessions | Create, list, restore, and delete user-owned chats | `backend/app/api/routes/sessions.py` |
| Upload | Multiple files per request; type and 25 MB/file validation | `backend/app/api/routes/upload.py` |
| Ingestion | Store originals in MinIO; Celery worker downloads, chunks, embeds, and indexes | `backend/app/services/ingestion_service.py` |
| RAG chat | Rewrites follow-up questions, retrieves session-filtered chunks, answers with Ollama | `backend/app/rag/document_chat/` |
| Persistence | PostgreSQL holds users, sessions, messages; Redis holds temporary history/status | `backend/app/repositories/` |
| Session deletion | Removes MinIO objects, Qdrant vectors, Redis session data, and PostgreSQL records | `backend/app/services/session_deletion_service.py` |
| Evaluation | Runs LangSmith datasets with correctness and/or CoT-QA evaluators | `backend/run_evaluations.py` |

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, TypeScript, Vite, React Router, TanStack Query, Zustand, Tailwind CSS |
| API | FastAPI, Pydantic, fastapi-users, SQLAlchemy async |
| Background work | Celery, RabbitMQ, Flower |
| Durable relational data | PostgreSQL 17, Alembic, asyncpg |
| Object storage | MinIO (S3-compatible) |
| Vector search | Qdrant, `langchain-qdrant` |
| RAG/LLM | LangChain; Ollama `mistral` chat model and `nomic-embed-text` embeddings by default |
| Evaluation | LangSmith and Google Gemini (`gemini-2.5-pro`) as the custom correctness judge |
| Local orchestration | Docker Compose |

## Scope Boundaries

- The Compose file starts the backend, worker, stores, broker, and Flower; it does **not** start or build the React SPA. The SPA is run separately with Vite in development.
- The upload API accepts eight extensions, but the current runtime document loader processes only `.pdf`, `.docx`, and `.txt`. See `05_rag_pipeline.md` for this material discrepancy.
- There are no repository test files or configured Python test runner. Existing validation is documentation/manual-check oriented plus the LangSmith evaluation script.
- The repository also contains a one-page `Microservices Architecture.pdf` reference file and a legacy PDF under `backend/data/`. Their contents could not be determined from the available command-line tools, so this pack does not rely on either document for architectural claims.
