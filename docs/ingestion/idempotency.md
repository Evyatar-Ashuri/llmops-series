# Idempotent Vector Indexing

[Back to ingestion overview](README.md)

A background task may execute more than once. For example, vector writes may succeed before the worker fails to commit the final document status. Repeating the task must not create duplicate vector points.

## Deterministic identifiers

Each chunk receives a UUIDv5 derived from the document ID and its position:

```python
chunk_id = uuid5(document_id, f"chunk:{index}")
```

Qdrant receives these identifiers explicitly. Upsert replaces an existing point with the same ID instead of allocating a new point.

```mermaid
flowchart LR
    subgraph First[First execution]
        A[Chunk 0 - ID A]
        B[Chunk 1 - ID B]
    end
    subgraph Retry[Repeated execution]
        C[Chunk 0 - ID A]
        D[Chunk 1 - ID B]
    end
    A --> Q[(Qdrant - two points)]
    B --> Q
    C --> Q
    D --> Q
```

## Validation and boundaries

A manual reprocessing check previously observed five points for a document before and after repeated ingestion. This validates the tested repeated-write scenario, not crash recovery or concurrent execution under all conditions.

The guarantee is scoped to stable document identity and chunk positions. It does not prevent duplicate computation, guarantee identical embedding values, remove obsolete points when chunking changes, or make the entire distributed workflow exactly-once.

See [reliability](reliability.md) for atomic claiming and versioned indexing improvements.
