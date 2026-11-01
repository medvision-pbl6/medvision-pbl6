# REAL HERMES CLINICAL SERVICE INTEGRATION STATUS

**Timestamp:** 2026-11-02T00:13:30+07:00  
**Scope:** Phase 1.2 Verification of Hermes Clinical Service & Clinical Decision Support (CDS)

---

## 1. Executive Classification Matrix

Per the Phase 1.2 strict classification rules (`REAL_PROVIDER_VERIFIED`, `MOCK_ONLY`, `PARTIALLY_INTEGRATED`, `BLOCKED`, `NOT_IMPLEMENTED`), the Hermes / Clinical Decision Support architecture in MedVision AI comprises **three distinct layers**, each classified below with direct code evidence:

| Layer / Module | Source Files | Status Classification | Reason & Evidence |
|---|---|---|---|
| **1. Web Backend Study-Level Hermes Workflow** | [`backend/app/integrations/hermes/client.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/integrations/hermes/client.py), [`backend/app/modules/hermes/routes.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/hermes/routes.py), [`backend/app/workers/tasks.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/workers/tasks.py#L222-L250) | **`PARTIALLY_INTEGRATED`** (Runtime active adapter: **`MOCK_ONLY`**; Live HTTP provider: **`BLOCKED`**) | Full DB schema (`HermesRun`, `HermesAssessment`, `HermesEvidence`, `HermesCitation`, `MissingDataRequest`), Celery worker pipeline, `HTTPHermesAdapter` contract (`POST http://hermes:8002/v1/assess`), and Doctor UI (`AnalysisPanel.tsx`, `HermesEvidence.tsx`) are implemented. However, `.env` has `HERMES_PROVIDER=mock` (`DevelopmentHermesAdapter`) and no live `hermes:8002` container or external LLM API key is provisioned. |
| **2. Local Hermes Case v2 Handoff & Skill Package** | [`hermes/app/case_v2_handoff.py`](file:///e:/ĐHNAM4HK1/PBL6/hermes/app/case_v2_handoff.py), [`hermes/app/case_v2_offline.py`](file:///e:/ĐHNAM4HK1/PBL6/hermes/app/case_v2_offline.py), [`hermes/docs/HERMES_WEB_INTEGRATION_HANDOFF.md`](file:///e:/ĐHNAM4HK1/PBL6/hermes/docs/HERMES_WEB_INTEGRATION_HANDOFF.md) | **`PARTIALLY_INTEGRATED`** (Offline rehearsal: verified with `MockTransport`; Clinical production mode: **`BLOCKED`**) | Contains 81 frozen clinical skill `.md` files (`hermes/skills/medvision-*`) and offline rehearsal harness running `AIAgent.run_conversation` over `httpx.MockTransport`. In `PRODUCTION_TRUSTED` mode (`case_v2_handoff.py:553`), it intentionally returns `status="BLOCKED"`, `code="IMMUTABLE_EVIDENCE_REQUIRED"`, `clinical_use_allowed=False`. |
| **3. Hospital Encounter Clinical Decision Support (CDS)** | [`backend/app/modules/hospital/cds.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/hospital/cds.py), [`backend/app/modules/hospital/care_routes.py`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/hospital/care_routes.py#L93-L108) | **`MOCK_ONLY`** | `POST /api/v1/encounters/{id}/cds` calls `DevelopmentMockClinicalDecisionSupport`, a deterministic rule-based helper (`provider="development-mock"`, `provider_version="rules-v1"`) that maps `organ_system` to differential categories and suggested baseline lab/imaging codes (`CBC`, `GLU`, `CXR`). |

---

## 2. Detailed Answers to Phase 1.2 Audit Questions

### 2.1. Current Hermes Provider & Endpoint
- **Active Environment Variable (`.env`):** `HERMES_PROVIDER=mock`, `HERMES_SERVICE_BASE_URL=http://hermes:8002`.
- **Adapter Selection ([`backend/app/integrations/hermes/client.py:34-35`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/integrations/hermes/client.py#L34-L35)):**
  - When `settings.hermes_provider == "mock"`, `get_hermes_adapter()` returns `DevelopmentHermesAdapter` (`service_version="mock-1"`, `is_mock=True`).
  - When `settings.hermes_provider == "http"`, `get_hermes_adapter()` returns `HTTPHermesAdapter`, which sends `POST {HERMES_SERVICE_BASE_URL}/v1/assess` with `Idempotency-Key` and `Authorization: Bearer {INTEGRATION_API_TOKEN}` via [`post_json`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/integrations/http.py).
  - Note: `HTTPHermesAdapter` explicitly enforces `if result.is_mock: raise ValueError("Live Hermes adapter returned mock output")`.

### 2.2. Where are requests actually sent, and is there an API Key or real LLM reasoning?
- In the current Docker Compose stack (`compose.yml`), **no `hermes` service container is defined** on port `8002`, and **no external LLM API key (`OPENAI_API_KEY` / `OPENROUTER_API_KEY` / `NOUS_API_KEY`) is configured**.
- All runtime requests to `POST /api/v1/studies/{study_id}/hermes-runs` are processed by the Celery worker (`process_hermes` in [`backend/app/workers/tasks.py:222`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/workers/tasks.py#L222)) calling `DevelopmentHermesAdapter.assess()` in-process.
- **No real medical LLM reasoning is performed at runtime.** The UI explicitly displays the safety banner:
  `DEVELOPMENT MOCK · no medical reasoning performed`.

### 2.3. How are `NEED_MORE_DATA` and `READY_FOR_REVIEW` generated?
1. **Triggering `NEED_MORE_DATA` vs `READY_FOR_REVIEW` ([`backend/app/workers/tasks.py:236`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/workers/tasks.py#L236)):**
   - Inside `process_hermes(run_id)`:
     ```python
     transition(db, study, "NEED_MORE_DATA" if output.missing_data else "READY_FOR_REVIEW", None)
     ```
   - In `DevelopmentHermesAdapter.assess()` ([`backend/app/integrations/hermes/client.py:25-26`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/integrations/hermes/client.py#L25-L26)):
     ```python
     missing = [] if payload["clinical"].get("chief_complaint") else [
         MissingData(field_name="chief_complaint", reason="Demonstration workflow requires a chief complaint.")]
     ```
   - If the study's `ClinicalInformation.chief_complaint` is empty when Hermes runs, `output.missing_data` is non-empty, `MissingDataRequest(field_name="chief_complaint", is_resolved=False)` is persisted, and the study transitions to **`NEED_MORE_DATA`**.
   - If `chief_complaint` is present, `output.missing_data` is empty (`[]`), and the study transitions to **`READY_FOR_REVIEW`**.
2. **Resolving `NEED_MORE_DATA` ([`backend/app/modules/hermes/routes.py:50-58`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/hermes/routes.py#L50-L58)):**
   - When a study is in `NEED_MORE_DATA`, calling `POST /api/v1/studies/{study_id}/hermes-runs` checks every unresolved `MissingDataRequest` against `ClinicalInformation`. If the requested field is still blank, it raises `422 MISSING_CLINICAL_DATA`; once populated via `PUT /api/v1/studies/{study_id}/clinical`, it marks `field.is_resolved = True` and queues a new `HermesRun` that transitions the study to `READY_FOR_REVIEW`.
   - Alternatively, a doctor can bypass Hermes via `POST /api/v1/studies/{study_id}/review-without-hermes` ([`routes.py:69-75`](file:///e:/ĐHNAM4HK1/PBL6/backend/app/modules/hermes/routes.py#L69-L75)), which transitions the study directly to `READY_FOR_REVIEW`.

### 2.4. Database Persistence & Doctor UI Display
- **Database Tables Verified:**
  - `hermes_runs` (`HermesRun`: `id`, `study_id`, `ai_result_id`, `adapter`, `status`, `error_message`)
  - `hermes_assessments` (`HermesAssessment`: `id`, `study_id`, `run_id`, `service_version`, `is_mock`, `assessment`, `draft_report`)
  - `hermes_evidence` (`HermesEvidence`: `id`, `assessment_id`, `description`)
  - `hermes_citations` (`HermesCitation`: `id`, `evidence_id`, `title`, `url`, `snippet`)
  - `missing_data_requests` (`MissingDataRequest`: `id`, `assessment_id`, `field_name`, `reason`, `is_resolved`)
- **Doctor UI Rendering:**
  - Verified in [`AnalysisPanel.tsx`](file:///e:/ĐHNAM4HK1/PBL6/frontend/src/features/doctor/AnalysisPanel.tsx) and [`HermesEvidence.tsx`](file:///e:/ĐHNAM4HK1/PBL6/frontend/src/features/doctor/HermesEvidence.tsx) during both `verify-doctor-browser.mjs` (`AI_PROVIDER=mock`) and `verify-real-ai-e2e.mjs` (`AI_PROVIDER=http`, where Hermes linked to real `ai_result_id: da45f4e8-d50d-4220-b532-6d0f9e882971`).

