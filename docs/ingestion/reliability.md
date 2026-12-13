# Reliability and Failure Boundaries

[Back to ingestion overview](README.md)

The ingestion pipeline spans PostgreSQL, MinIO, RabbitMQ, Redis and Qdrant. Each system has its own failure boundary; a database transaction cannot atomically commit operations across all of them.

## Commit-to-publish gap

```mermaid
sequenceDiagram
    participant A as API
    participant M as MinIO
    participant P as PostgreSQL
    participant B as RabbitMQ
    A->>M: Store original
    A->>P: Commit pending document
    Note over A: Process fails before publication
    Note over P,B: Document exists but no task is queued
```

A proposed transactional outbox would persist a publication intent in the same PostgreSQL transaction as the document record. A separate relay would publish pending events with retries and publisher confirmation. Duplicate publication would still need to be tolerated by consumers.

## Current limitations and proposed improvements

| Failure boundary | Current risk | Proposed improvement |
|---|---|---|
| Object storage before database commit | Orphaned MinIO objects after rollback | Compensation and reconciliation job |
| Database commit before broker publish | Pending documents without tasks | Transactional outbox |
| Concurrent delivery | Multiple workers may process the same document | Atomic claim with recoverable lease |
| Worker loss | Stale processing state or incomplete indexing | Recovery policy, reconciliation and failure-injection tests |
| Task references | Ownership check does not fully bind document ID to session and object key | Validate the complete document association |
| Parallel document tasks | Redis session status may be inconsistent | Aggregate document states |
| Partial vector writes or changed chunking | Partial visibility or obsolete points | Versioned indexing and cleanup |
| Terminal failure | Duplicate upload cannot recover failed document | Explicit authorized reprocessing workflow |
| Format validation | Accepted extensions exceed loader support | Shared format registry |

## Delivery semantics

Database uniqueness prevents duplicate document records, and deterministic vector IDs prevent duplicate points for stable chunk identities. Neither mechanism prevents all repeated execution or lost work. The current pipeline should not be described as end-to-end exactly-once or as providing guaranteed recovery from every crash.

Recommended validation includes concurrent uploads, broker outages, worker termination, partial vector writes and recovery of stranded documents. These are proposed tests, not completed verification.
