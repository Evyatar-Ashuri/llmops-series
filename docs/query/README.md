# Query Pipeline

The query pipeline answers questions against indexed documents within an authorized chat session. Unlike ingestion, answer generation runs within the HTTP request; only durable chat-message persistence is delegated to Celery.

```mermaid
flowchart TD
    UI[React frontend] --> API[POST /chat]
    API --> A[Authenticate and verify session ownership]
    A --> H[Load conversation history]
    H --> R[(Redis)]
    H -->|Cache miss| PG[(PostgreSQL)]
    H --> C[Contextualize question - Mistral]
    C --> E[Embed retrieval query - Ollama]
    E --> Q[Session-filtered MMR retrieval - Qdrant]
    Q --> F[Format retrieved context]
    F --> G[Generate answer - Mistral]
    H --> G
    A -->|Original question| G
    G --> V[Validate answer]
    V --> U[Append conversation turn to Redis]
    U --> B[Publish persistence task]
    B --> HTTP[Return JSON answer]
    B --> MQ[RabbitMQ]
    MQ --> W[Celery worker]
    W --> PG
```

## Design overview

| Component | Responsibility |
|---|---|
| FastAPI / ChatService | Authorization and request orchestration |
| Redis | Low-latency conversation history |
| PostgreSQL | Durable session and message records |
| Ollama / Mistral | Question contextualization and answer generation |
| Ollama / nomic-embed-text | Retrieval query embeddings |
| Qdrant | Session-filtered semantic retrieval |
| RabbitMQ / Celery | Background message persistence |

## Detailed design

- [Request flow](request-flow.md)
- [Conversation history](conversation-history.md)
- [Question contextualization](contextualization.md)
- [Semantic retrieval and MMR](retrieval.md)
- [Answer generation](answer-generation.md)
- [Message persistence](message-persistence.md)
- [Reliability and trade-offs](reliability.md)

Implementation reference: `backend/app/api/routes/chat.py`, `backend/app/services/`, `backend/app/rag/document_chat/`, `backend/app/repositories/`, and `backend/app/worker/`. This documentation describes the recorded query design; exact configuration and call ordering should be checked against the current source before publication.
