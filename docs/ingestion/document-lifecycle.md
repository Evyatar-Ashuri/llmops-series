# Document Lifecycle and Retries

[Back to ingestion overview](README.md)

PostgreSQL stores document-level processing state. Redis separately stores session-level ingestion status for application use.

```mermaid
stateDiagram-v2
    [*] --> pending: Upload committed
    pending --> processing: Worker starts
    processing --> ready: Indexing succeeds
    processing --> pending: Processing fails, retry available
    processing --> failed: Processing fails, retries exhausted
```

| State | Meaning |
|---|---|
| `pending` | Accepted document awaiting processing or retry |
| `processing` | Worker has started processing |
| `ready` | Successful indexing recorded in PostgreSQL |
| `failed` | Processing failure after retry exhaustion |

The worker skips documents already marked `ready` or `failed`. For failures handled inside the processing block, it rolls back the database session, records `pending` or `failed`, commits the status and propagates the exception to Celery.

## Retry policy

- Maximum three retries after the initial attempt.
- Fixed five-second retry countdown.
- Late acknowledgements and a prefetch multiplier of one are configured.

Late acknowledgements alone do not guarantee redelivery for every worker-loss scenario. Failures outside the guarded processing block may not update document state as shown above.

## Session-level status

Redis status is updated by individual ingestion tasks. It is not currently an aggregate of all document states, so parallel tasks can overwrite each other's session status. A session marked ready is not proof that every document has finished processing.

See [reliability](reliability.md) for proposed recovery and aggregation improvements.
