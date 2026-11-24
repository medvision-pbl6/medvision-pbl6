# API Conventions

## Hermes workup handoff

`GET /api/v1/studies/{study_id}/hermes-workup` returns the latest structured proposal and its gate status to a doctor. `POST /api/v1/studies/{study_id}/hermes-workup/approve` accepts `{ "assessment_id": "<UUID>", "service_codes": ["CBC", "CHEST_CT"] }` and returns a newly created hospital order, its items and the still-closed reassessment gate. Missing catalog service/destination yields `HERMES_WORKUP_SERVICE_UNCONFIGURED` (422); stale/mock/unapproved source yields `HERMES_WORKUP_SOURCE_NOT_APPROVED` (409). The call is not a Hermes inference endpoint. See [handoff](HERMES-CLINICAL-WORKUP-HANDOFF.md).

## Base Path

All API endpoints are prefixed with:
```
/api/v1
```

## Naming Conventions

- URL paths: `kebab-case` (e.g., `/api/v1/ai-results`)
- JSON keys: `snake_case` (Python native, Pydantic default)
- Query parameters: `snake_case`

## HTTP Methods

| Method | Purpose                     |
|--------|-----------------------------|
| GET    | Retrieve resource(s)        |
| POST   | Create a new resource       |
| PUT    | Full update of a resource   |
| PATCH  | Partial update              |
| DELETE | Remove a resource           |

## HTTP Status Codes

| Code | Usage                            |
|------|----------------------------------|
| 200  | Successful retrieval/update      |
| 201  | Resource created                 |
| 204  | Successful deletion (no body)    |
| 400  | Bad request / validation error   |
| 401  | Unauthenticated                  |
| 403  | Forbidden / insufficient role    |
| 404  | Resource not found               |
| 409  | Conflict (e.g., duplicate)       |
| 422  | Unprocessable entity (Pydantic)  |
| 500  | Internal server error            |
| 503  | Service unavailable              |

## Error Envelope (Planned)

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable description",
    "details": [...]
  },
  "request_id": "uuid-v4"
}
```

## Request ID / Correlation ID (Planned)

Every request will carry a correlation ID (via header or middleware) for tracing across services.

## Pagination (Planned)

```json
{
  "items": [...],
  "total": 100,
  "page": 1,
  "page_size": 20
}
```

## Phase 01 Status

Only two endpoints exist:
- `GET /api/v1/health` — service health check
- `GET /api/v1/ready` — readiness probe (DB + Redis)

Business endpoints will be added in subsequent phases.
## MVP implemented contracts

Auth: POST /auth/login (JSON email/password), POST /auth/refresh, POST /auth/logout, GET /auth/me. Login returns access_token/token_type/user; refresh cookie is HttpOnly. Auth mutations require an allowed Origin header. Business endpoints use Bearer JWT and DB-backed session/RBAC checks. Errors use the documented error envelope with request_id; validation errors never echo sensitive input. X-Request-ID is validated as UUID or generated.

MVP routes: /patients, /studies, study /clinical, /laboratory, /documents, /dicom, /ingest, /ai-jobs, /ai, /hermes-runs, /hermes, /review/*, /reports; report /sign and /release require confirmed=true and the saved revision. Patient report access always checks ownership, even for multi-role users. Admin routes /admin/users, /roles, /audit, /dashboard are permission-protected. Raw DICOM/PDF bodies avoid trusting filename extensions. See OpenAPI and SETUP.md for examples.
