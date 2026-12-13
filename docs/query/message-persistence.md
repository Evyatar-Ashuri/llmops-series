# Message Persistence

[Back to overview](README.md)

After successful answer generation, the service appends the user and assistant messages to Redis and publishes a Celery task for durable PostgreSQL persistence. This is a write-behind pattern: the HTTP request does not wait for the worker's database commit.

```mermaid
sequenceDiagram
    participant A as ChatService
    participant R as Redis
    participant B as RabbitMQ
    participant W as Celery worker
    participant P as PostgreSQL
    A->>R: Append user and assistant messages
    A->>B: Publish persistence task
    A-->>A: Return answer to API caller
    B->>W: Deliver task
    W->>P: Persist message pair in transaction
    P-->>W: Commit
```

The documented persistence task uses automatic retry with exponential backoff and up to five retries. A transaction protects the message pair within PostgreSQL, but does not make Redis and broker publication atomic. Exactly-once persistence is not established; retry-safe message identifiers or uniqueness constraints require verification.
