# Reliability and Trade-offs

[Back to overview](README.md)

The query path combines synchronous model inference with asynchronous durable message persistence. This improves perceived history responsiveness but introduces cross-store consistency risks.

```mermaid
flowchart TD
    A[Append turn to Redis] --> B{Publish succeeds?}
    B -->|Yes| C[Worker persists turn]
    B -->|No or process crash| D[Turn may exist only in cache]
    D --> E[Cache expiry or loss]
    E --> F[Potential history loss]
```

| Risk | Potential improvement (not implemented here) |
|---|---|
| Redis write succeeds but task publication fails | Commit messages and outbox event together in PostgreSQL; update cache from durable state |
| Duplicate task execution | Stable turn/message IDs and database uniqueness |
| Concurrent turns read stale history | Per-session sequencing or optimistic concurrency |
| Slow model inference | Timeouts, concurrency limits, streaming |
| Excessive requests | Distributed per-user rate limiting |
| Unbounded prompt size | Token-aware history and context budgeting |
| Irrelevant or malicious retrieved text | Retrieval evaluation, prompt-injection defenses and grounding checks |

PostgreSQL-first persistence would change the current write-behind design and add request latency. An outbox provides recoverable publication, not exactly-once delivery. Redis can remain a derived cache with invalidation or repair. These are design alternatives, not claims of existing functionality.
