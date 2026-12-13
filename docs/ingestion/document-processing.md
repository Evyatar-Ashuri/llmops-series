# Document Processing

[Back to ingestion overview](README.md)

The Celery task processes one document at a time. It opens its own database session, verifies session ownership and checks document status before starting work.

```mermaid
flowchart TD
    A[Celery ingestion task] --> B[Check ownership and status]
    B --> C[Mark processing and commit]
    C --> D[Download original from MinIO]
    D --> E[Temporary directory]
    E --> F[Document loader]
    F --> G[Recursive text splitter]
    G --> H[Attach metadata and derive chunk IDs]
    H --> I[Ollama embedding model]
    I --> J[(Qdrant upsert)]
    J --> K[Update Redis session status]
    K --> L[Mark document ready and commit]
```

Terminal documents are skipped. The diagram shows the successful processing path; see [document lifecycle](document-lifecycle.md) for retries.

## Loading and chunking

The worker downloads the original object into a `TemporaryDirectory`, which is cleaned up on normal context-manager exit, including ordinary exceptions.

| Format | Loader |
|---|---|
| PDF | `PyPDFLoader` |
| DOCX | `Docx2txtLoader` |
| TXT | `TextLoader` |

LangChain documents contain extracted text (`page_content`) and metadata. The recursive character splitter uses a target chunk size of 1,000 characters and an overlap of 200 characters. These are character-based settings, not token counts or guarantees of equal chunk length.

```mermaid
flowchart LR
    D[Extracted text] --> S[Recursive splitter]
    S --> A[Chunk 0]
    S --> B[Chunk 1]
    S --> C[Chunk 2]
    A -. Shared boundary text .- B
    B -. Shared boundary text .- C
```

Smaller chunks improve retrieval granularity; overlap helps preserve context across boundaries at the cost of additional storage and embedding work.

## Embeddings and indexing

Ollama serves `nomic-embed-text`, which converts text chunks into dense vectors. Qdrant stores vectors together with the original chunk text and metadata. The collection uses cosine distance. The metadata includes `session_id`, `document_id` and `chunk_index`; session filtering restricts retrieval to the relevant conversation.

The generative model used for conversational question rewriting and answer generation is not required for document embedding.

## Implementation entry points

- `backend/app/worker/tasks/ingestion_tasks.py`
- `backend/app/services/ingestion_service.py`
- `backend/app/rag/document_ingestion/ingestor.py`
- `backend/app/repositories/qdrant_repository.py`
