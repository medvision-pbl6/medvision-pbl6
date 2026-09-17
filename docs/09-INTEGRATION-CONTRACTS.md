# Integration Contracts

## Overview

MedVision Web Platform integrates with two external services:

```
┌──────────────────┐
│  FastAPI Backend  │
│  (Web Platform)   │
└──────┬───────┬───┘
       │       │
       ▼       ▼
┌──────────┐ ┌──────────┐
│AI Service│ │  Hermes  │
│(External)│ │(External)│
└──────────┘ └──────────┘
```

## AI Service

- **Direction**: Backend → AI Service (HTTP client)
- **Base URL**: Configured via `AI_SERVICE_BASE_URL` environment variable
- **Purpose**: Submit medical images/data for AI analysis, receive prediction results
- **Contract**: AI Results are treated as **immutable** once received
- **Failure Mode**: If AI Service is unavailable, the Web Platform continues to function. AI results show as "pending" or "unavailable."

### Placeholder Location
- `backend/app/integrations/ai/` — client abstraction (interface only in Phase 01)

## Hermes Service

- **Direction**: Backend → Hermes Service (HTTP client)
- **Base URL**: Configured via `HERMES_SERVICE_BASE_URL` environment variable
- **Purpose**: Submit clinical context for reasoning, receive assessments and draft reports
- **Contract**: Hermes Assessment is **separate from AI Result** and **separate from Final Report**
- **Failure Mode**: If Hermes is unavailable, the Web Platform continues to function. Doctor can still review AI results directly.

### Placeholder Location
- `backend/app/integrations/hermes/` — client abstraction (interface only in Phase 01)

## Rules

1. Web Backend does NOT implement AI inference or Hermes reasoning internally.
2. Integration layer uses abstracted clients — implementation can be swapped without affecting domain logic.
3. Both services communicate via HTTP REST APIs.
4. Timeouts and retry policies will be configured in the integration clients.
## Implemented MVP wire contract

Configuration: INTEGRATION_MODE=http|mock (default http; mock only development), INTEGRATION_TIMEOUT_SECONDS=30, optional INTEGRATION_API_TOKEN as Bearer. HTTP adapters do not follow redirects and cap response bodies at 2 MiB. Invalid output is rejected before immutable results are committed. URLs are trusted server configuration, never user-supplied fetch targets.

AI POST {AI_SERVICE_BASE_URL}/v1/analyze:
- Idempotency-Key: persistent AIJob UUID, identical across its bounded attempts.
- JSON: study_id, clinical {chief_complaint, history, notes}, symptoms[], laboratory[], images[].
- Each image has instance id, SOP/class/syntax UIDs, dimensions/frame metadata, checksum, size and dicom_base64 containing original bytes; no storage key is exposed. Aggregate original images are bounded by MAX_UPLOAD_BYTES.
- Response: model_name, model_version, preprocessing_version, threshold_version, summary, is_mock=false, findings[].
- Finding: label, probability in [0,1], description, localizations[].
- Localization: instance_id, kind="BOX", frame (zero-based), x, y, width, height in image pixels; must remain inside that study's image/frame.

Hermes POST {HERMES_SERVICE_BASE_URL}/v1/assess:
- Idempotency-Key: persistent HermesRun UUID.
- JSON: study_id, clinical, symptoms, laboratory, ai_result including findings.
- Response: service_version, assessment, draft_report, is_mock=false, evidence[{description,citations[{title,url}]}], missing_data[{field_name,reason}].
- Missing field names are chief_complaint, history, notes. Missing values must be supplied before a rerun.
- Citation URLs must be HTTP(S). The web UI treats returned text as text, not HTML.

Canonical Pydantic schemas: backend/app/integrations/contracts.py. Extra response fields, nonfinite numbers, invalid probabilities and cross-study/out-of-bounds localization are rejected. Live services must implement this negotiated adapter contract; their availability and clinical correctness are not implied by mock verification.

Queue API: POST /studies/{id}/ai-jobs with {idempotency_key}; GET /studies/{id}/ai. Hermes: POST /studies/{id}/hermes-runs; GET /studies/{id}/hermes. Doctor fallback: POST /studies/{id}/review-without-hermes after AI completion. Results, reviews and reports remain separate records.

The consumer holds a database transaction/row lock while processing one job. This intentionally simple MVP approach is crash-safe, but slow calls temporarily serialize mutations on that study. Processing transitions become visible together at commit. AI retry is three attempts; Hermes retry is explicit. Beat is one singleton process embedded in the development worker; use an independent singleton scheduler for a production topology.


## Hermes evidence categories (2026-09-17)

Each evidence item accepts optional category SUPPORTING, CONTRADICTING or UNSPECIFIED. Omitted values and historical rows remain UNSPECIFIED. The Web app persists the service-supplied category and displays it without inferring medical support or contradiction. Citations remain supplied by the external service. Missing-data requests remain separate. Migration 0004 adds the category without changing existing immutable records.
