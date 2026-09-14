# State machines

All study state changes go through the studies transition service, with row locking, event and audit records in the same transaction.

```mermaid
stateDiagram-v2
[*] --> DRAFT
DRAFT --> UPLOADING
UPLOADING --> INGESTED
INGESTED --> AI_QUEUED
AI_QUEUED --> AI_PROCESSING
AI_PROCESSING --> AI_COMPLETED
AI_PROCESSING --> INGESTED: retry after failure
AI_COMPLETED --> HERMES_PROCESSING
HERMES_PROCESSING --> NEED_MORE_DATA
HERMES_PROCESSING --> READY_FOR_REVIEW
NEED_MORE_DATA --> HERMES_PROCESSING: context updated
AI_COMPLETED --> READY_FOR_REVIEW: manual fallback
READY_FOR_REVIEW --> DOCTOR_REVIEWING
DOCTOR_REVIEWING --> REVIEWED
REVIEWED --> SIGNED
SIGNED --> RELEASED
RELEASED --> ARCHIVED
```

Job states: QUEUED, PROCESSING, COMPLETED, FAILED. External errors remain visible and retryable; they never remove image access.

ReportVersion: DRAFT → SIGNED → RELEASED. Signed content stays immutable; release only changes publication metadata. Amendments create a new DRAFT version without hiding an already released version from its patient. Only a doctor signs/releases; patient identity is checked on every report request.
