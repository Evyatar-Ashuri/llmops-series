# RAG Pipeline

## End-to-End Flow

```mermaid
sequenceDiagram
  participant U as User / SPA
  participant API as FastAPI
  participant M as MinIO
  participant R as Redis
  participant B as RabbitMQ/Celery
  participant W as Worker
  participant O as Ollama
  participant Q as Qdrant
  participant P as PostgreSQL

  U->>API: POST /sessions
  API->>P: create session
  U->>API: POST /upload (files, session_id)
  API->>M: put original objects
  API->>R: status=processing
  API->>B: enqueue ingest_document_task
  B->>W: run task
  W->>P: verify session ownership
  W->>M: download to TemporaryDirectory
  W->>W: load and split documents
  W->>O: create embeddings
  W->>Q: index chunks with session_id metadata
  W->>R: create cache session; status=ready
  U->>API: POST /chat
  API->>R: read/hydrate history
  API->>O: rewrite question
  API->>Q: MMR retrieve session-filtered chunks
  API->>O: answer with retrieved context
  API->>R: append turn
  API->>B: enqueue persist_chat_messages
  B->>W: persist turn
  W->>P: save user and assistant messages
```

## Upload and Ingestion

1. `POST /upload` checks a declared allowlist and `MAX_FILE_SIZE` (25 MiB), sanitizes the filename stem, and writes each file to the MinIO `documents` bucket.
2. Object key format is `{user_id}/{session_id}/{six-hex-prefix}_{safe_filename}`.
3. The API sets Redis ingestion status to `processing` and enqueues `ingest_document_task` with session/user IDs and object keys.
4. The task creates a worker-only `AsyncSession` and `IngestionService`, which first verifies the session belongs to the supplied user.
5. `IngestionService` creates a `tempfile.TemporaryDirectory`, downloads each MinIO object, and passes paths to `ChatIngestor`. The directory is removed on completion or error.
6. `load_documents()` supports **only** PDF (`PyPDFLoader`), DOCX (`Docx2txtLoader`), and UTF-8 TXT (`TextLoader`).
7. `RecursiveCharacterTextSplitter` creates 1,000-character chunks with 200-character overlap by default.
8. `QdrantRepository.add_documents()` stamps every chunk with `metadata.session_id`, creates `document_chunks` on demand using the embedding dimension, and indexes with Ollama embeddings.
9. The service creates the Redis session and sets status `ready`. Any exception marks status `failed`, wraps it in `DocumentPortalException`, and Celery retries ingestion up to three times with a fixed five-second countdown.

## Important Format Discrepancy

The UI and `/upload` endpoint accept `.pdf`, `.docx`, `.txt`, `.pptx`, `.md`, `.csv`, `.xlsx`, and `.xls`. The active loader silently warns and skips every type except `.pdf`, `.docx`, and `.txt`; if a request contains only unsupported-at-loader files, ingestion fails with `No valid documents loaded`. This is verified directly from `backend/app/api/routes/upload.py` and `backend/app/rag/document_ingestion/document_loader.py`.

The separate `document_ingestion/file_storage.py` helper also lists database formats, but it is not part of the MinIO/Celery upload flow; `ChatIngestor.build_retriever()` is unused by that flow.

## Retrieval and Answering

```mermaid
flowchart LR
  H[Redis / PostgreSQL\nchat history] --> RQ[Contextualize prompt + Ollama]
  I[New user input] --> RQ
  RQ --> V[Session-filtered Qdrant retriever]
  V --> C[Format retrieved chunk text]
  C --> QA[QA prompt + Ollama]
  H --> QA
  I --> QA
  QA --> A[Validated answer string]
```

`ChatService` loads history from Redis. On a cache miss, it reads the latest 100 PostgreSQL messages and copies them to Redis. It converts stored roles to LangChain `HumanMessage`/`AIMessage` objects.

`ConversationalRAG`:

1. loads `ChatOllama` from `ModelLoader`;
2. builds a Qdrant retriever with the YAML defaults: top 10, MMR, `fetch_k=20`, `lambda_mult=0.5`, and a `metadata.session_id` filter;
3. uses the contextualization prompt to rewrite the latest input into a standalone retrieval query;
4. joins retrieved `page_content` values as context;
5. invokes the QA prompt, which requires retrieved-only answers, `I don't know.` on missing context, and no more than three sentences;
6. validates a non-empty string up to 4,096 characters before returning it.

The answer is synchronous within the API request. After a successful response, the service appends both messages to Redis and enqueues durable PostgreSQL persistence. A worker task uses automatic retry with exponential backoff (maximum five retries) for message persistence.

## Deletion

Session deletion cleans all stores by session: MinIO prefix, Qdrant metadata filter, Redis `session:{id}:*` keys, then PostgreSQL messages/session. There is no per-document deletion endpoint or file-level vector metadata in the active ingestion implementation.
