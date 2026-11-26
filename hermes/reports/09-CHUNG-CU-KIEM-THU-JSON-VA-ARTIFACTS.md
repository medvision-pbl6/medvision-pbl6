# Giai đoạn 8: Tập hợp Bằng chứng Kiểm thử Máy đọc (JSON Evidence & Verification Artifacts)

> **Dự án:** MedVision Hospital AI Platform (`medvision-pbl6`)  
> **Nguồn trích xuất:** `.runtime/hermes-case-v2/handoff-v1/smoke-summary.json`, `.runtime/e2-web-workflow/api.json`, `.runtime/e2-web-workflow/browser.json`, `hermes/contracts/v1/`  

---

## 1. Bằng chứng Kiểm thử Ngoại tuyến Hermes M1–M3 (`smoke-summary.json`)

Tệp gốc: `.runtime/hermes-case-v2/handoff-v1/smoke-summary.json`

```json
{
  "clinical_use_allowed": false,
  "contract_version": "1.0",
  "fixtures": {
    "multi-positive": {
      "clinical_use_allowed": false,
      "fake_posts": 14,
      "native_skill_view_calls": 7,
      "stages": 7,
      "status": "OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED"
    },
    "one-positive": {
      "clinical_use_allowed": false,
      "fake_posts": 8,
      "native_skill_view_calls": 4,
      "stages": 4,
      "status": "OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED"
    },
    "unknown-missing": {
      "clinical_use_allowed": false,
      "fake_posts": 6,
      "native_skill_view_calls": 3,
      "stages": 3,
      "status": "OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED"
    },
    "zero-positive": {
      "clinical_use_allowed": false,
      "fake_posts": 6,
      "native_skill_view_calls": 3,
      "stages": 3,
      "status": "OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED"
    }
  },
  "production_status": "BLOCKED",
  "status": "M3_HANDOFF_SMOKE_COMPLETED"
}
```

---

## 2. Bằng chứng Kiểm thử Luồng API E2 & Hermes Clinical Gate (`api.json`)

Tệp gốc: `.runtime/e2-web-workflow/api.json`

```json
{
  "status": "E2_WEB_WORKFLOW_PASS",
  "study_id": "239522c7-7b7e-4af3-952e-bdf9c99ba0a9",
  "study_code": "S-A01E9B84E39F",
  "model_version": "v4-e2-beta099-best-epoch-11",
  "checkpoint_sha256": "cdbf31bec73904c334f39dd1bac3cd850cc1f3f43dc8a278b659109db12a804a",
  "ai_job_states": [
    "QUEUED",
    "PROCESSING",
    "COMPLETED"
  ],
  "findings": 14,
  "heatmaps": 14,
  "hermes_mode": "clinical_gate_blocked",
  "hermes_assessments": 0,
  "doctor_actions": [
    "ACCEPT",
    "EDIT",
    "REJECT",
    "ADD"
  ],
  "report_released": true,
  "patient_isolation": true,
  "ai_immutable_after_review": true,
  "elapsed_seconds": 28.53
}
```

---

## 3. Bằng chứng Kiểm thử Trình duyệt E2 & Hermes Web Demo (`browser.json`)

Tệp gốc: `.runtime/e2-web-workflow/browser.json`

```json
{
  "status": "E2_WEB_BROWSER_PASS",
  "study_id": "239522c7-7b7e-4af3-952e-bdf9c99ba0a9",
  "study_code": "S-A01E9B84E39F",
  "staff_result": true,
  "doctor_detail": {
    "model": true,
    "realAI": true,
    "noHermes": true,
    "mockHermes": false,
    "scoreDisclaimer": true,
    "hermesDemo": true,
    "findingChips": 15
  },
  "doctor_viewer": {
    "visible": true,
    "map_width": 384,
    "map_height": 384,
    "overlay_alpha": 128
  },
  "patient_report": {
    "syntheticReport": true,
    "aiInternalsHidden": true
  },
  "browser_exceptions": 0
}
```

---

## 4. Bằng chứng Kiểm thử Chặn Production Khi Chưa Có EvidenceSet (`blocked-production-response.json`)

Tệp gốc: `hermes/contracts/v1/blocked-production-response.json`

```json
{
  "blockers": [
    "IMMUTABLE_EVIDENCE_REQUIRED",
    "SKILL_CONTRACT_VERSION_UNSUPPORTED",
    "P01_PROVENANCE_INCOMPLETE",
    "P06_TOOL_COVERAGE_INCOMPLETE",
    "CLINICAL_POLICY_NOT_APPROVED",
    "HERMES_PROVIDER_NOT_APPROVED"
  ],
  "canonical_validation": {
    "checked_results": 0,
    "notes": "No production EvidenceSet was supplied or verified.",
    "profile": "case_v2_jcs_rfc8785",
    "status": "NOT_PROVIDED"
  },
  "case_hermes_run_completed": false,
  "case_v2_version": "2.0",
  "clinical_use_allowed": false,
  "code": "IMMUTABLE_EVIDENCE_REQUIRED",
  "contract_version": "1.0",
  "demo_marker": "SYNTHETIC — DEMO ONLY — NOT FOR CLINICAL USE",
  "evidence_trust_state": "UNTRUSTED_NO_IMMUTABLE_EVIDENCE",
  "immutable_evidence_set_created": false,
  "mode": "PRODUCTION_TRUSTED",
  "signed_or_released_report_created": false,
  "status": "BLOCKED",
  "synthetic": null
}
```
