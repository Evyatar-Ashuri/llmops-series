# Upload Flow

[Back to ingestion overview](README.md)

`POST /upload` accepts multipart files and a session identifier. The authenticated user's ownership of the session is verified before storage operations. The upload service validates the entire batch before processing individual files.

```mermaid
sequenceDiagram
    participant C as Client
    participant A as FastAPI / UploadService
    participant P as PostgreSQL
    participant M as MinIO
    participant R as Redis
    participant B as RabbitMQ
    C->>A: POST /upload
    A->>P: Verify session ownership
    A->>A: Validate batch
    loop Each file
        A->>A: Calculate SHA-256
        A->>P: Insert document if absent
        alt New document
            A->>M: Store original object
        else Duplicate
            A->>A: Record skipped file
        end
    end
    A->>P: Commit transaction
    opt New documents accepted
        A->>R: Set session processing
        A->>B: Publish task per document
    end
    A-->>C: Upload response
```

## Validation

| Constraint | Limit |
|---|---|
| Files per request | 5 |
| File size | 25 MiB |
| Aggregate size | 100 MiB |
| Filename length | 255 characters |
| Empty files | Rejected |
| File extensions | Allowlist |

These are application-level checks after multipart parsing, not a transport-level request size limit. The extension allowlist is currently broader than the active document loaders.

## Storage and task contract

A document record contains its ID, session ID, original filename, content hash, object key, file size, status and timestamps. The original binary is stored in MinIO using the following key structure:

```text
{user_id}/{session_id}/{uuid4_hex}_{safe_filename}
```

The database transaction commits before tasks are published. Each task carries references rather than file bytes:

```json
{
  "user_id": "<uuid>",
  "session_id": "<uuid>",
  "document_id": "<uuid>",
  "file_key": "<object-key>"
}
```

A successful upload response confirms acceptance and task submission, not completed indexing. Duplicate files are skipped while new files in the batch can proceed. PostgreSQL rollback does not undo MinIO writes; see [reliability](reliability.md).

## Implementation entry points

- `backend/app/api/routes/upload.py`
- `backend/app/services/upload_service.py`
- `backend/app/utils/file_validation.py`
- `backend/app/repositories/sqlalchemy_document_repository.py`
