# MVP Status

## Real AI continuation — 2026-09-23

The fresh Chrome workflow used the trained DenseNet121 baseline (14 outputs) through the real Celery/HTTP service, with independently mock Hermes. It created clinical/lab/DICOM data, persisted 14 real findings and heatmaps, exercised Doctor ACCEPT/EDIT/REJECT/ADD, signed and released a report, checked correct-patient access and other-patient denial, and inspected Admin jobs/audit.

Evidence: verification/real-ai/final-browser-e2e.json. Historical mock rows remain identified as mock; no historical result was rewritten. UI score language distinguishes radiographic model scores from calibrated disease probabilities. Patient internal AI/review/heatmap calls return 403.

Viewer alignment is numerically checked at six reference points during zoom/pan/window-level/invert/reset; additional browser.json checks resize and a confirmed 90-degree Cornerstone presentation rotation. Maximum observed error is below 0.00008 CSS pixel. Class switching verifies actual PNG SHA-256 against its finding's persisted artifact, including legitimate all-zero CAMs. Original DICOM and manual controls remain available with AI service stopped; service was restored.

Backend: 28 pytest tests, Ruff, mypy (74 source files) PASS. Frontend typecheck/build PASS; full and production npm audits report zero vulnerabilities. AI source tests: 20 PASS, including malformed metadata, missing/corrupt checkpoint, input rejection, unavailable GPU, simulated OOM and CAM failure. CPU/CUDA measurements and final image verification are recorded in AI-INFERENCE-BENCHMARK.md.

This is engineering/demo verification on synthetic data. Clinical status remains NOT_CLINICALLY_VALIDATED.


## FOUNDATION
- Docker development environment: IMPLEMENTED
- PostgreSQL: IMPLEMENTED
- pgvector: IMPLEMENTED
- Redis: IMPLEMENTED
- React frontend: IMPLEMENTED
- FastAPI backend: IMPLEMENTED
- Alembic: IMPLEMENTED
- hot reload: IMPLEMENTED
- DB persistence: IMPLEMENTED

## AUTH / RBAC
- login: IMPLEMENTED
- JWT access token: IMPLEMENTED
- refresh cookie: IMPLEMENTED
- refresh rotation/revocation: IMPLEMENTED
- logout: IMPLEMENTED
- DB-backed sessions: IMPLEMENTED
- role/permission checks: IMPLEMENTED
- demo accounts via seed/env: IMPLEMENTED

## DOMAIN
- Patient: IMPLEMENTED
- Study: IMPLEMENTED
- Clinical information: IMPLEMENTED
- Laboratory: IMPLEMENTED
- Study lifecycle/state machine: IMPLEMENTED

## DICOM
- secure DICOM upload: IMPLEMENTED
- DICOM validation: IMPLEMENTED
- original file preservation: IMPLEMENTED
- size checks: IMPLEMENTED
- rollback cleanup: IMPLEMENTED
- access control: IMPLEMENTED
- DICOM Viewer: IMPLEMENTED
- real image rendering in Chrome: IMPLEMENTED
- zoom: IMPLEMENTED
- pan: IMPLEMENTED
- invert: IMPLEMENTED
- AI overlay: IMPLEMENTED
- doctor annotation: IMPLEMENTED

## AI INTEGRATION
- external-service adapter pattern: IMPLEMENTED
- development mock: IMPLEMENTED
- worker/job processing: IMPLEMENTED
- retry: IMPLEMENTED
- provenance: IMPLEMENTED
- real-service implementation: EXTERNAL SERVICE

## HERMES INTEGRATION
- external-service adapter pattern: IMPLEMENTED
- development mock: IMPLEMENTED
- assessment: IMPLEMENTED
- evidence: IMPLEMENTED
- citations: IMPLEMENTED
- missing data flow: IMPLEMENTED
- READY_FOR_REVIEW: IMPLEMENTED
- real-service implementation: EXTERNAL SERVICE

## DOCTOR
- Worklist: IMPLEMENTED
- Doctor Review: IMPLEMENTED
- ACCEPT: IMPLEMENTED
- EDIT: IMPLEMENTED
- REJECT: IMPLEMENTED
- ADD: IMPLEMENTED
- AI Result stored separately from Doctor Review: IMPLEMENTED

## REPORT
- Report revisions: IMPLEMENTED
- Doctor sign-off: IMPLEMENTED
- Release: IMPLEMENTED
- signed report immutability: IMPLEMENTED
- patient access only after RELEASED: IMPLEMENTED

## ADMIN
- Users: IMPLEMENTED
- Roles: IMPLEMENTED
- Audit: IMPLEMENTED
- Job status: IMPLEMENTED

## ENTERPRISE FEATURES
- Multi-tenant / Federation: P1
- Advanced billing: P2
