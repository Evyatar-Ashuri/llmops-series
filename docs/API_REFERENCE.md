# Multi-Document Chat API — Reference

API version: **1.0.0** · OpenAPI: **3.1.0**

## Overview

Development base URL: `http://localhost:8000`. Browser requests may use the Vite proxy at `http://localhost:5173`. Paths have no `/api` prefix.

This reference describes the supplied runtime OpenAPI snapshot. Examples are synthetic. Runtime behavior not expressed by the schema is identified separately; this is not a live code audit.

## Authentication

Protected operations declare the `rag_auth` cookie (`APIKeyCookie`). Use an authenticated browser session or a locally obtained cookie. Never commit real cookies or OAuth credentials. Local registration and password login are not listed in this snapshot.

## Endpoint index

| Method | Path | Cookie required | Declared success |
|---|---|---|---|
| GET | `/health` | No | 200 |
| POST | `/upload` | Yes | 200 |
| POST | `/chat` | Yes | 200 |
| GET | `/sessions` | Yes | 200 |
| POST | `/sessions` | Yes | 201 |
| GET | `/sessions/{session_id}/messages` | Yes | 200 |
| GET | `/sessions/{session_id}/documents` | Yes | 200 |
| GET | `/sessions/{session_id}/ingestion-status` | Yes | 200 |
| DELETE | `/sessions/{session_id}` | Yes | 204 |
| GET | `/auth/google/authorize` | No | 200 |
| GET | `/auth/google/callback` | No | 200 |
| GET | `/auth/google/logout` | No | 200 |
| GET | `/auth/google/me` | Yes | 200 |

## Endpoint details

### GET `/health`

Health.

**Authentication:** Not declared.

**Parameters**

No path or query parameters.

**Request body**

None declared.

**Request example**

```bash
curl -i -X GET 'http://localhost:8000/health'
```

**Declared responses**

| Status | Description |
|---|---|
| 200 | Successful Response |

Observed health response: `{"status":"ok"}` (schema does not specify fields).

### POST `/upload`

Upload.

**Authentication:** Required (rag_auth cookie).

**Parameters**

No path or query parameters.

**Request body**

Content-Type: `multipart/form-data` (required).

| Field | Type | Required |
|---|---|---|
| `session_id` | string (uuid) | Yes |
| `files` | array of string (binary) | Yes |

**Request example**

```bash
curl -i -X POST -b "rag_auth=$RAG_AUTH" -F "session_id=550e8400-e29b-41d4-a716-446655440000" -F "files=@report.pdf" -F "files=@notes.txt" 'http://localhost:8000/upload'
```

**Declared responses**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

**Success response example**

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "Summarize the document.",
  "file_keys": [
    "example/report.pdf"
  ],
  "status": "processing"
}
```

Upload acceptance does not establish ingestion completion; consult the ingestion-status endpoint. File limits and supported formats are not declared in this snapshot.

### POST `/chat`

Chat.

**Authentication:** Required (rag_auth cookie).

**Parameters**

No path or query parameters.

**Request body**

Content-Type: `application/json` (required).

| Field | Type | Required |
|---|---|---|
| `session_id` | string | Yes |
| `message` | string | Yes |

**Request example**

```bash
curl -i -X POST -b "rag_auth=$RAG_AUTH" -H 'Content-Type: application/json' -d '{"session_id": "550e8400-e29b-41d4-a716-446655440000", "message": "Summarize the document."}' 'http://localhost:8000/chat'
```

**Declared responses**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

**Success response example**

```json
{
  "answer": "The document describes the topic."
}
```

The schema declares `session_id` as a string, not a UUID-formatted string.

### GET `/sessions`

List Sessions.

**Authentication:** Required (rag_auth cookie).

**Parameters**

No path or query parameters.

**Request body**

None declared.

**Request example**

```bash
curl -i -X GET -b "rag_auth=$RAG_AUTH" 'http://localhost:8000/sessions'
```

**Declared responses**

| Status | Description |
|---|---|
| 200 | Successful Response |

**Success response example**

```json
{
  "sessions": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "title": "New Chat 1",
      "created_at": "2026-01-01T12:00:00Z",
      "updated_at": "2026-01-01T12:00:00Z",
      "ingestion_status": "idle",
      "ready_for_chat": false,
      "document_count": 0
    }
  ]
}
```

### POST `/sessions`

Create Session.

**Authentication:** Required (rag_auth cookie).

**Parameters**

No path or query parameters.

**Request body**

None declared.

**Request example**

```bash
curl -i -X POST -b "rag_auth=$RAG_AUTH" 'http://localhost:8000/sessions'
```

**Declared responses**

| Status | Description |
|---|---|
| 201 | Successful Response |

**Success response example**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "New Chat 1",
  "created_at": "2026-01-01T12:00:00Z",
  "updated_at": "2026-01-01T12:00:00Z"
}
```

### GET `/sessions/{session_id}/messages`

Get Session Messages.

**Authentication:** Required (rag_auth cookie).

**Parameters**

| Name | Location | Type | Required |
|---|---|---|---|
| `session_id` | path | string (uuid) | True |

**Request body**

None declared.

**Request example**

```bash
curl -i -X GET -b "rag_auth=$RAG_AUTH" 'http://localhost:8000/sessions/550e8400-e29b-41d4-a716-446655440000/messages'
```

**Declared responses**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

**Success response example**

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "messages": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "role": "user",
      "content": "Summarize the document.",
      "created_at": "2026-01-01T12:00:00Z"
    }
  ]
}
```

### GET `/sessions/{session_id}/documents`

Get Session Documents.

**Authentication:** Required (rag_auth cookie).

**Parameters**

| Name | Location | Type | Required |
|---|---|---|---|
| `session_id` | path | string (uuid) | True |

**Request body**

None declared.

**Request example**

```bash
curl -i -X GET -b "rag_auth=$RAG_AUTH" 'http://localhost:8000/sessions/550e8400-e29b-41d4-a716-446655440000/documents'
```

**Declared responses**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

**Success response example**

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "documents": [
    {
      "file_key": "example/report.pdf",
      "name": "report.pdf"
    }
  ]
}
```

### GET `/sessions/{session_id}/ingestion-status`

Get Ingestion Status.

**Authentication:** Required (rag_auth cookie).

**Parameters**

| Name | Location | Type | Required |
|---|---|---|---|
| `session_id` | path | string (uuid) | True |

**Request body**

None declared.

**Request example**

```bash
curl -i -X GET -b "rag_auth=$RAG_AUTH" 'http://localhost:8000/sessions/550e8400-e29b-41d4-a716-446655440000/ingestion-status'
```

**Declared responses**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

**Success response example**

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "ready",
  "ready_for_chat": false
}
```

### DELETE `/sessions/{session_id}`

Delete Session.

**Authentication:** Required (rag_auth cookie).

**Parameters**

| Name | Location | Type | Required |
|---|---|---|---|
| `session_id` | path | string (uuid) | True |

**Request body**

None declared.

**Request example**

```bash
curl -i -X DELETE -b "rag_auth=$RAG_AUTH" 'http://localhost:8000/sessions/550e8400-e29b-41d4-a716-446655440000'
```

**Declared responses**

| Status | Description |
|---|---|
| 204 | Successful Response |
| 422 | Validation Error |

No response body declared.

### GET `/auth/google/authorize`

Google Authorize.

**Authentication:** Not declared.

**Parameters**

No path or query parameters.

**Request body**

None declared.

**Request example**

```bash
curl -i -X GET 'http://localhost:8000/auth/google/authorize'
```

**Declared responses**

| Status | Description |
|---|---|
| 200 | Successful Response |

OAuth navigation endpoint: historical project documentation describes browser redirects rather than JSON responses. The snapshot declares 200 with an unspecified schema; actual redirect status and headers require source/runtime verification. Callback example is illustrative only; real code and state must come from the OAuth flow.

### GET `/auth/google/callback`

Google Callback.

**Authentication:** Not declared.

**Parameters**

| Name | Location | Type | Required |
|---|---|---|---|
| `code` | query | string | True |
| `state` | query | string | True |

**Request body**

None declared.

**Request example**

```bash
curl -i -X GET 'http://localhost:8000/auth/google/callback?code=EXAMPLE_CODE&state=EXAMPLE_STATE'
```

**Declared responses**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

OAuth navigation endpoint: historical project documentation describes browser redirects rather than JSON responses. The snapshot declares 200 with an unspecified schema; actual redirect status and headers require source/runtime verification. Callback example is illustrative only; real code and state must come from the OAuth flow.

### GET `/auth/google/logout`

Logout.

**Authentication:** Not declared.

**Parameters**

No path or query parameters.

**Request body**

None declared.

**Request example**

```bash
curl -i -X GET 'http://localhost:8000/auth/google/logout'
```

**Declared responses**

| Status | Description |
|---|---|
| 200 | Successful Response |

OAuth navigation endpoint: historical project documentation describes browser redirects rather than JSON responses. The snapshot declares 200 with an unspecified schema; actual redirect status and headers require source/runtime verification. Callback example is illustrative only; real code and state must come from the OAuth flow.

### GET `/auth/google/me`

Me.

**Authentication:** Required (rag_auth cookie).

**Parameters**

No path or query parameters.

**Request body**

None declared.

**Request example**

```bash
curl -i -X GET -b "rag_auth=$RAG_AUTH" 'http://localhost:8000/auth/google/me'
```

**Declared responses**

| Status | Description |
|---|---|
| 200 | Successful Response |

**Success response example**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "is_active": true,
  "is_superuser": false,
  "is_verified": false,
  "full_name": "Example User",
  "picture_url": "https://example.com/avatar.png"
}
```

## Schema reference

Required means required by the JSON schema; nullable and optional are distinct.

### Body_upload_upload_post

| Field | Type | Required | Default / notes |
|---|---|---|---|
| `session_id` | string (uuid) | Yes | — |
| `files` | array of string (binary) | Yes | — |

### ChatMessageRead

| Field | Type | Required | Default / notes |
|---|---|---|---|
| `id` | string (uuid) | Yes | — |
| `role` | string | Yes | — |
| `content` | string | Yes | — |
| `created_at` | string (date-time) | Yes | — |

### ChatRequest

| Field | Type | Required | Default / notes |
|---|---|---|---|
| `session_id` | string | Yes | — |
| `message` | string | Yes | — |

### ChatResponse

| Field | Type | Required | Default / notes |
|---|---|---|---|
| `answer` | string | Yes | — |

### HTTPValidationError

| Field | Type | Required | Default / notes |
|---|---|---|---|
| `detail` | array of ValidationError | No | — |

### SessionCreateResponse

| Field | Type | Required | Default / notes |
|---|---|---|---|
| `id` | string (uuid) | Yes | — |
| `title` | string or null | Yes | — |
| `created_at` | string (date-time) | Yes | — |
| `updated_at` | string (date-time) | Yes | — |

### SessionDocumentRead

| Field | Type | Required | Default / notes |
|---|---|---|---|
| `file_key` | string | Yes | — |
| `name` | string | Yes | — |

### SessionDocumentsResponse

| Field | Type | Required | Default / notes |
|---|---|---|---|
| `session_id` | string (uuid) | Yes | — |
| `documents` | array of SessionDocumentRead | Yes | — |

### SessionIngestionStatusResponse

| Field | Type | Required | Default / notes |
|---|---|---|---|
| `session_id` | string (uuid) | Yes | — |
| `status` | string | Yes | One of: idle, processing, ready, failed |
| `ready_for_chat` | boolean | Yes | — |

### SessionListResponse

| Field | Type | Required | Default / notes |
|---|---|---|---|
| `sessions` | array of SessionSummary | Yes | — |

### SessionMessagesResponse

| Field | Type | Required | Default / notes |
|---|---|---|---|
| `session_id` | string (uuid) | Yes | — |
| `messages` | array of ChatMessageRead | Yes | — |

### SessionSummary

| Field | Type | Required | Default / notes |
|---|---|---|---|
| `id` | string (uuid) | Yes | — |
| `title` | string or null | Yes | — |
| `created_at` | string (date-time) | Yes | — |
| `updated_at` | string (date-time) | Yes | — |
| `ingestion_status` | string | No | "idle" |
| `ready_for_chat` | boolean | No | false |
| `document_count` | integer | No | 0 |

### UploadResponse

| Field | Type | Required | Default / notes |
|---|---|---|---|
| `session_id` | string (uuid) | Yes | — |
| `message` | string | Yes | — |
| `file_keys` | array of string | Yes | — |
| `status` | string | No | "processing" |

### UserRead

| Field | Type | Required | Default / notes |
|---|---|---|---|
| `id` | string (uuid) | Yes | — |
| `email` | string (email) | Yes | — |
| `is_active` | boolean | No | true |
| `is_superuser` | boolean | No | false |
| `is_verified` | boolean | No | false |
| `full_name` | string or null | No | — |
| `picture_url` | string or null | No | — |

### ValidationError

| Field | Type | Required | Default / notes |
|---|---|---|---|
| `loc` | array of string or integer | Yes | — |
| `msg` | string | Yes | — |
| `type` | string | Yes | — |
| `input` | any | No | — |
| `ctx` | object | No | — |

## Contract limitations

Only status codes declared in the snapshot are listed. Authentication failures, ownership checks, business errors, upload constraints and redirect behavior require verification against current source or integration tests. The ingestion status description lists idle, processing, ready and failed, but the schema does not enforce an enum.

Regenerate the OpenAPI snapshot after API changes and review this reference for drift.
