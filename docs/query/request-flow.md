# Request Flow

[Back to overview](README.md)

The client sends an authenticated `POST /chat` request with a session identifier and a message. ChatService validates the input and verifies ownership before accessing session-scoped history or vectors.

```json
{"session_id":"<session UUID>","message":"How does it work?"}
```

```mermaid
flowchart TD
    A[POST /chat] --> B[Authenticate user]
    B --> C[Validate input and verify ownership]
    C --> D{Authorized and valid?}
    D -->|No| E[Reject request]
    D -->|Yes| F[ChatService]
    F --> G[Conversational RAG]
    G --> H[Validate answer and record turn]
    H --> I[JSON response]
```

The response contains an `answer` string. Generation is request-bound, not a background Celery job. This does not imply that the implementation uses only blocking I/O. Streaming is not implemented in the documented design.
