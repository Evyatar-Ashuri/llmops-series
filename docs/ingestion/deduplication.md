# Document Deduplication

[Back to ingestion overview](README.md)

Deduplication prevents identical binary content from being uploaded more than once within the same session. It is independent of the original filename and does not attempt semantic similarity detection.

The upload service calculates SHA-256 in 1 MiB blocks using a thread pool, avoiding a full-file allocation for hashing and direct blocking of the API event loop by the hashing operation.

## Database-enforced uniqueness

```sql
UNIQUE (session_id, file_hash)
```

The repository uses PostgreSQL `INSERT ... ON CONFLICT DO NOTHING RETURNING id` against the named uniqueness constraint. A successful insert returns a document ID; a conflict is treated as a duplicate.

```mermaid
sequenceDiagram
    participant A as Request A
    participant P as PostgreSQL
    participant B as Request B
    A->>P: Insert session S, hash H
    B->>P: Insert session S, hash H
    Note over P: Unique constraint arbitrates concurrent inserts
    P-->>A: Document ID
    A->>P: Commit
    P-->>B: No row returned
    Note over B: Skip duplicate
```

This illustrates one possible successful transaction ordering. If the first transaction rolls back, the competing insert may succeed instead. A preliminary SELECT alone cannot provide this guarantee.

| Scenario | Result |
|---|---|
| Same content, same session | Duplicate |
| Renamed file, same content and session | Duplicate |
| Same filename, different content | Accepted |
| Same content, different session | Accepted |

Deduplication is distinct from [idempotent vector indexing](idempotency.md). A failed document currently retains its uniqueness key, so uploading the same content again is not a recovery mechanism.
