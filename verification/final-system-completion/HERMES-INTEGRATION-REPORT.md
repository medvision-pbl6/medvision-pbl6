# MEDVISION AI PLATFORM — HERMES INTEGRATION REPORT

**Date:** 2026-11-01  
**Scope:** Hermes Clinical Service (`Study`-level Reasoning) & Encounter-level Clinical Decision Support (`CDS`)

---

## 1. Architecture & Separation of Concerns

In strict compliance with `AGENTS.md` Rule 10 (*"Không implement AI/Hermes internals trong Web repo"*) and Rule 11 (*"AI Result và Doctor Review là concepts riêng"*), the MedVision Web platform integrates with clinical reasoning services through clean, typed adapter contracts and durable database records:

1. **Study-Level Hermes Clinical Service (`HermesAdapter`):**
   - **Adapter Implementation:** `backend/app/integrations/hermes/client.py` (`HTTPHermesAdapter` for external HTTP `/v1/assess` service and `DevelopmentHermesAdapter` for development mock).
   - **Contract Validation:** `backend/app/integrations/contracts.py` (`HermesResponse`, `Evidence`, `Citation`, `MissingData`) with `ConfigDict(extra="forbid", allow_inf_nan=False)`.
   - **Durable Worker Execution:** `backend/app/workers/tasks.py` (`process_hermes` triggered by Celery Beat task `medvision.drain`).
   - **API Endpoints:** `backend/app/modules/hermes/routes.py` (`GET /api/v1/studies/{study_id}/hermes`, `POST /api/v1/studies/{study_id}/hermes-runs`, `POST /api/v1/studies/{study_id}/review-without-hermes`).
   - **Database Persistence (`backend/app/modules/hermes/models.py`):**
     - `hermes_runs` (`HermesRun`: `study_id`, `ai_result_id`, `adapter`, `status`, `error_code`, `completed_at`)
     - `hermes_assessments` (`HermesAssessment`: `run_id`, `study_id`, `assessment`, `draft_report`, `service_version`, `is_mock`)
     - `hermes_evidence` (`HermesEvidence`: `assessment_id`, `category IN ('SUPPORTING','CONTRADICTING','UNSPECIFIED')`, `description`)
     - `hermes_citations` (`HermesCitation`: `evidence_id`, `title`, `url`)
     - `missing_data_requests` (`MissingDataRequest`: `assessment_id`, `field_name`, `reason`, `is_resolved`)

2. **Encounter-Level Clinical Decision Support (`ClinicalDecisionSupportClient`):**
   - **Implementation:** `backend/app/modules/hospital/cds.py` (`DevelopmentMockClinicalDecisionSupport`).
   - **API Endpoints:** `backend/app/modules/hospital/care_routes.py` (`POST /api/v1/encounters/{encounter_id}/decision-support`, `GET /api/v1/encounters/{encounter_id}/decision-support`).
   - **Database Persistence (`backend/app/modules/hospital/models.py`):**
     - `clinical_decision_runs` (`ClinicalDecisionRun`: `encounter_id`, `requested_by`, `provider`, `provider_version`, `status`, `input_summary`, `limitations`)
     - `differential_suggestions` (`DifferentialSuggestion`: `run_id`, `condition`, `support_level`, `supporting_evidence`, `missing_evidence`, `suggested_tests`)

---

## 2. Configuration, Credentials & Security Boundaries

| Setting | Source (`backend/app/core/config.py`) | Default / Dev Value | Production Guard |
|---|---|---|---|
| `INTEGRATION_MODE` | `.env` | `mock` | Must be `http` when `APP_ENV != "development"` (`ValueError("Mock integrations are development-only")`) |
| `HERMES_PROVIDER` | `.env` (`settings.hermes_provider`) | `mock` (or inherits `INTEGRATION_MODE`) | Rejects `mock` in non-development environments; `HTTPHermesAdapter` also rejects any response with `is_mock=True` |
| `HERMES_SERVICE_BASE_URL` | `.env` | `http://hermes:8002` | Required when `hermes_provider == "http"` |
| `INTEGRATION_API_TOKEN` | `.env` | Bearer token header | Sent as `Authorization: Bearer <token>` with `Idempotency-Key` and `X-Request-ID` |
| `INTEGRATION_TIMEOUT_SECONDS` | `.env` | `30` seconds (`connect=5`) | Streaming response capped at `max_bytes = 2 MiB` (`post_json` in `backend/app/integrations/http.py`) |

---

## 3. Request & Response Payloads

### 3.1. Study-Level Hermes Input Payload (`clinical_payload` + `ai_result`)
Constructed in `backend/app/workers/tasks.py` (`lines 57–64, 210–214`):
```json
{
  "study_id": "a8e7a96a-b0c9-49c3-a84b-03a5e4053975",
  "clinical": {
    "chief_complaint": "Khó thở, ho sốt 3 ngày",
    "history": "Ho đờm, sốt 38.5C, đau ngực nhẹ",
    "notes": "X-quang ngực thẳng PA"
  },
  "symptoms": [],
  "laboratory": [],
  "ai_result": {
    "id": "...",
    "summary": "DEVELOPMENT MOCK — no medical inference performed.",
    "is_mock": true,
    "findings": [
      {
        "label": "Synthetic demonstration finding",
        "probability": 0.42
      }
    ]
  }
}
```

### 3.2. Study-Level Hermes Output Contract (`HermesResponse`)
```json
{
  "service_version": "mock-1",
  "is_mock": true,
  "assessment": "DEVELOPMENT MOCK — no medical reasoning performed.",
  "draft_report": "DEVELOPMENT MOCK DRAFT. Doctor must independently author and verify the report.",
  "evidence": [
    {
      "category": "UNSPECIFIED",
      "description": "Synthetic fixture; no external evidence or fabricated citations.",
      "citations": []
    }
  ],
  "missing_data": []
}
```

---

## 4. End-to-End Verification Scenarios Executed

Both standalone and encounter-linked Hermes workflows were verified end-to-end against live PostgreSQL + Redis + Celery worker containers (`verification/final-system-completion/EVIDENCE/verification-summary.json`):

1. **Scenario A — Missing Clinical Data (`NEED_MORE_DATA`) & Resubmission (`READY_FOR_REVIEW`):**
   - Study `6df44298-3f7f-425d-917a-df33ccdcf7c9` was ingested and analyzed by AI without a `chief_complaint`.
   - `POST /studies/{id}/hermes-runs` queued a `HermesRun`, and Celery worker `process_hermes` created `HermesAssessment` (`8ba798c8-3dd1-4b7b-bdbf-dea2ba533b2d`) with `MissingDataRequest(field_name="chief_complaint", is_resolved=False)` and transitioned the Study to `NEED_MORE_DATA`.
   - Attempting `POST /studies/{id}/hermes-runs` before supplying `chief_complaint` is blocked with `422 MISSING_CLINICAL_DATA`.
   - After saving `PUT /studies/{id}/clinical` with `chief_complaint: "Ho sốt 3 ngày bổ sung cho Hermes"`, resubmitting `POST /studies/{id}/hermes-runs` marked `MissingDataRequest.is_resolved = True` and transitioned the Study to `READY_FOR_REVIEW`.

2. **Scenario B — Hospital Encounter Imaging Order → Auto-Clinical Context → Hermes `READY_FOR_REVIEW`:**
   - When `IMAGING_STAFF` created Study `S-087590B82AD1` (`a8e7a96a-b0c9-49c3-a84b-03a5e4053975`) from `DiagnosticOrderItem` via `POST /diagnostic-items/{id}/imaging-study`, the backend automatically populated `ClinicalInformation` from the parent `Encounter`.
   - After DICOM upload, ingestion, and AI completion, `IMAGING_STAFF` triggered `POST /studies/{id}/hermes-runs`, which transitioned the study directly to `READY_FOR_REVIEW` for the Doctor.

3. **Scenario C — Fallback Independent Review (`POST /studies/{id}/review-without-hermes`):**
   - Verified in `backend/tests/test_workflow.py`: if Hermes fails (`HERMES_UNAVAILABLE_OR_INVALID_OUTPUT`) or the Doctor elects independent review at `AI_COMPLETED`, `POST /studies/{id}/review-without-hermes` transitions the Study directly to `READY_FOR_REVIEW` with audit reason `"Doctor elected independent review without Hermes"`.

4. **Scenario D — Encounter-Level Clinical Decision Support (`POST /encounters/{id}/decision-support`):**
   - Executed on Encounter `db0c36c5-7fab-4551-a1fa-e39cdf4ecb0f` (`organ_system="RESPIRATORY"`), persisting `ClinicalDecisionRun` (`6a9c8ccb-e31a-41f9-ac92-b82ce28de119`) and `DifferentialSuggestion` (`condition="Bệnh lý hô hấp cần phân biệt"`, `suggested_tests="CBC; CXR"`), rendered in `DoctorDecisionSupportPanel.tsx` (`EVIDENCE/09-doctor-encounter-vitals-bmi-cds.png`).

