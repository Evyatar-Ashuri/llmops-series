# LLMOps Series

### Multi-Document Conversational RAG Platform

A full-stack AI application for document-grounded conversations, built with a distributed Python backend, asynchronous document processing, and session-isolated vector retrieval.

Upload documents, build a private knowledge base, and interact with your data through context-aware conversations powered by locally hosted language models.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-DC382D?logo=redis&logoColor=white)
![Celery](https://img.shields.io/badge/Celery-37814A?logo=celery&logoColor=white)
![RabbitMQ](https://img.shields.io/badge/RabbitMQ-FF6600?logo=rabbitmq&logoColor=white)

---

## Overview

LLMOps Series combines Retrieval-Augmented Generation (RAG) with distributed backend engineering to provide an interactive, document-based question-answering experience.

The system separates document ingestion from query processing, enabling asynchronous workloads, independent document processing, persistent conversation history, and session-scoped knowledge retrieval.

## Key Features

- **Conversational RAG** — Context-aware question answering with conversation history and follow-up question contextualization.
- **Multi-Document Ingestion** — Asynchronous document processing through distributed Celery workers.
- **Content-Based Deduplication** — SHA-256 hashing and database-level uniqueness constraints.
- **Idempotent Vector Storage** — Deterministic vector identifiers to prevent duplicate chunks during repeated ingestion.
- **Document Lifecycle Tracking** — Persistent document statuses and independent task retries.
- **Session Isolation** — User-owned chat sessions with isolated document retrieval.
- **Hybrid Persistence** — PostgreSQL for durable data, Redis for caching, MinIO for object storage, and Qdrant for vector search.
- **Authentication** — Google OAuth integration.
- **Local AI Models** — LLM inference and embedding generation through Ollama.

## System Architecture

```mermaid
flowchart TD
    UI["React / TypeScript"] --> API["FastAPI"]

    API --> PG[("PostgreSQL")]
    API --> REDIS[("Redis")]
    API --> MINIO[("MinIO")]
    API --> MQ["RabbitMQ"]

    MQ --> WORKER["Celery Workers"]
    WORKER --> MINIO
    WORKER --> PG
    WORKER --> REDIS
    WORKER --> EMB["Embedding Model"]
    WORKER --> QDRANT[("Qdrant")]

    API --> RAG["Conversational RAG"]
    RAG --> QDRANT
    RAG --> EMB
    RAG --> LLM["Language Model"]

    EMB --> OLLAMA["Ollama"]
    LLM --> OLLAMA
```

The application is organized around two primary workflows:

- **Ingestion Pipeline** — File validation, content hashing, object storage, asynchronous processing, chunking, embedding generation, and vector indexing.
- **Query Pipeline** — Conversation history, question contextualization, session-filtered vector retrieval, context construction, and LLM response generation.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy |
| Distributed Processing | Celery, RabbitMQ |
| Relational Database | PostgreSQL, Alembic |
| Caching & Session State | Redis |
| Object Storage | MinIO |
| Vector Database | Qdrant |
| AI & RAG | LangChain, Ollama, Mistral, nomic-embed-text |
| Authentication | Google OAuth, FastAPI Users |
| Task Monitoring | Flower |
| Infrastructure | Docker, Docker Compose |

## Engineering Highlights

The backend emphasizes modularity, reliability, and separation of concerns through:

- Layered architecture inspired by Clean Architecture.
- Dependency Inversion and Dependency Injection.
- Protocol-based interfaces and Repository Pattern.
- Asynchronous I/O and distributed task execution.
- Database constraints and transaction management.
- Content-based deduplication and idempotent processing.
- Session-scoped data access and retrieval.

## Repository Structure

```text
llmops_series/
├── backend/             # API, domain logic, RAG, workers, and migrations
├── frontend/            # React application
├── docs/                # Technical documentation
├── docker-compose.yml   # Local development environment
└── .env.example         # Environment configuration template
```

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Ollama
- Google OAuth credentials

### 1. Configure the environment

```bash
cp .env.example .env
```

Fill in the required credentials in `.env`. Comments in `.env.example` separate required values, optional values, Compose overrides, and names the application does not read. Register the Google redirect URI `http://localhost:8000/auth/google/callback`.

### 2. Prepare the AI models

Ensure Ollama is running locally and download the required models. Containers use the base URL in `backend/app/config/config.yaml` (`http://host.docker.internal:11434`):

```bash
ollama pull mistral
ollama pull nomic-embed-text
```

### 3. Start the application

```bash
docker compose up -d --build
```

### 4. Apply database migrations

```bash
docker compose exec app alembic upgrade head
```

### Service Endpoints

| Service | URL |
|---|---|
| Web Application | http://localhost:5173 |
| FastAPI / Swagger UI | http://localhost:8000/docs |
| Flower | http://localhost:5555 |
| RabbitMQ Management | http://localhost:15672 |
| MinIO Console | http://localhost:9001 |
| Qdrant Dashboard | http://localhost:6333/dashboard |
| DbGate | http://localhost:3000 |

## Documentation

The current documentation set is [`docs/project-knowledge/`](docs/project-knowledge/INDEX.md).

| Document | Description |
|---|---|
| [System Architecture](docs/project-knowledge/02_architecture.md) | Service topology, component responsibilities, and design decisions |
| [Ingestion and Query Pipelines](docs/project-knowledge/05_rag_pipeline.md) | Document processing, retrieval, conversational context, and response generation |
| [Backend Architecture](docs/project-knowledge/03_backend.md) | Design patterns, dependency management, and application layers |
| [API Reference](docs/project-knowledge/06_api_reference.md) | Endpoints, request schemas, and authentication |
| [Development and Operations](docs/project-knowledge/07_configuration.md) | Configuration, migrations, and local operational commands |

## Project Status

Actively developed as a hands-on exploration of conversational AI systems, distributed backend architecture, and reliable document processing.

Current development focuses on system reliability, scalability, maintainability, and production-oriented engineering practices.