# Document Ingestion

The ingestion pipeline converts uploaded documents into searchable vector representations. It separates request-time validation and storage from background document processing, allowing the API to respond without waiting for embedding generation.

## Architecture

```mermaid
flowchart TD
    UI[React Frontend] --> API[FastAPI - POST /upload]
    subgraph Upload[Request-time upload]
        API --> V[Authorize and validate]
        V --> H[SHA-256 and atomic document insert]
        H --> S[Store original file in MinIO]
        S --> C[Commit document metadata]
        C --> P[Publish one task per new document]
    end
    H -.-> DB[(PostgreSQL)]
    S -.-> M[(MinIO)]
    P --> B[RabbitMQ]
    P --> R[HTTP response]
    subgraph Processing[Background processing]
        W[Celery Worker] --> L[Download and load document]
        L --> T[Split text into chunks]
        T --> E[Generate embeddings via Ollama]
        E --> Q[(Qdrant - vector upsert)]
        Q --> D[Mark document ready]
    end
    B --> W
    M -.-> L
    D -.-> DB
    P -.-> Redis[(Redis - session status)]
    D -.-> Redis
```

The diagram shows the successful path for a newly accepted document; duplicate and failure paths are covered separately. Redis status updates occur within the upload and ingestion flows, rather than as part of the PostgreSQL transaction.

## Design principles

- **Separation of concerns:** PostgreSQL stores document metadata, MinIO stores original files, and Qdrant stores searchable chunks.
- **Asynchronous execution:** RabbitMQ and Celery decouple HTTP requests from document processing.
- **Document-level granularity:** each accepted document receives its own background task.
- **Duplicate prevention:** a session-scoped content hash and database uniqueness constraint prevent duplicate document records.
- **Idempotent indexing:** deterministic chunk identifiers allow repeated vector writes without creating duplicate points under stable chunking.

## Detailed documentation

| Topic | Description |
|---|---|
| [Upload flow](upload-flow.md) | Authorization, validation, storage and task publication |
| [Document processing](document-processing.md) | Loading, chunking, embeddings and vector storage |
| [Deduplication](deduplication.md) | Content hashing and concurrent uploads |
| [Idempotency](idempotency.md) | Deterministic vector identifiers and repeated execution |
| [Document lifecycle](document-lifecycle.md) | Status transitions and retries |
| [Reliability](reliability.md) | Failure boundaries and planned improvements |

The current implementation does not guarantee end-to-end exactly-once processing.
