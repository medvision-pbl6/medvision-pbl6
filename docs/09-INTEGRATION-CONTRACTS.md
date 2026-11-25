# Integration Contracts

## Gated clinical workup extension

`HermesResponse.workup_tests` is an optional bounded list of distinct `{service_code, reason}` candidates. Allowed codes are CBC, CRP, SPUTUM_CULTURE, ABG and CHEST_CT; mock output cannot contain candidates. The backend stores them separately from a diagnostic order. A doctor must explicitly approve a subset, after which the hospital module validates active `ServiceCatalog` rows, LAB/IMAGING category and room/department before creating order items and tickets in one transaction. Result confirmation is the existing authenticated `verified_by`/`verified_at` step. Completion records a blocked reassessment intent; the current clinical provider gate prevents any automatic LLM call with patient results. See [handoff](HERMES-CLINICAL-WORKUP-HANDOFF.md).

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

Configuration: INTEGRATION_MODE=http|mock (default http; mock only development), INTEGRATION_TIMEOUT_SECONDS=30, optional INTEGRATION_API_TOKEN as Bearer. HTTP adapters do not follow redirects. AI responses are capped at 16 MiB including 14 PNG heatmaps per admitted image; Hermes remains capped at 2 MiB. Invalid output is rejected before immutable results are committed. URLs are trusted server configuration, never user-supplied fetch targets.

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

The consumer holds a database transaction/row lock while processing one job. This intentionally simple MVP approach is crash-safe, but slow calls temporarily serialize mutations on that study. AI PROCESSING is committed as a recoverable claim before inference; expired claims recover after AI_JOB_LEASE_SECONDS (default 180), with bounded attempts. Result/state writes then commit atomically. AI retry defaults to three attempts; Hermes retry is explicit. Beat is one singleton process embedded in the development worker; use an independent singleton scheduler for a production topology.


## Hermes evidence categories (2026-09-17)

Each evidence item accepts optional category SUPPORTING, CONTRADICTING or UNSPECIFIED. Omitted values and historical rows remain UNSPECIFIED. The Web app persists the service-supplied category and displays it without inferring medical support or contradiction. Citations remain supplied by the external service. Missing-data requests remain separate. Migration 0004 adds the category without changing existing immutable records.

## Real AI extension (2026-09-23)

AI_PROVIDER and HERMES_PROVIDER independently override INTEGRATION_MODE. AI uses its own AI_SERVICE_TOKEN, 5-second connect and AI_READ_TIMEOUT_SECONDS=120 read timeout. Explicit mock remains development-only. Admin dashboard exposes resolved ai_provider and hermes_provider independently.

The canonical AI endpoint remains /v1/analyze; /v1/predict intentionally aliases the same service handler. X-Request-ID matches the persistent job UUID. Real responses require provenance {provider:real, checkpoint_sha256, ai_repository_commit, service_version, ordered_labels, request_id, device, timing_ms}, plus warnings[]. The adapter rejects wrong correlation/checkpoint, mock output, missing image coverage, label order/count mismatch, nonfinite scores or malformed schema.

Each real finding adds instance_id, threshold and positive. Threshold/decision must both be present or both null; when present positive equals probability >= threshold. Probability is the legacy wire name for an uncalibrated sigmoid model score. Canonical labels remain English in DB/API; UI translation does not alter model identifiers.

Localization kind HEATMAP adds heatmap_png_base64, map_width/map_height (384), full original image geometry and frame 0. The worker validates PNG header/dimensions, image ownership and bounds; it saves the file through existing storage, records checksum and pixel_mapping=half_pixel_full_image, and exposes a permission-checked GET /studies/{id}/ai/localizations/{localization_id}/artifact URL. Storage keys/base64 are not included in result-list responses. Legacy BOX is retained for mock compatibility.

Migration 0005 adds provenance/warnings and per-finding image/threshold/decision columns. Historical mock rows remain immutable; empty legacy provenance is presented as provider=mock when is_mock=true. Hermes receives the persisted AIResult (including provenance/findings), symptoms, clinical, laboratory and study context; it remains independently labeled mock.
