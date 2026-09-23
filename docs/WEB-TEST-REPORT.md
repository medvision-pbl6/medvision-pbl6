# MEDVISION WEB INDEPENDENT TEST REPORT

## Environment

Commit: 0b2f801
Branch: dev
Docker: Docker Desktop 4.78.0 / Engine 29.5.3
Backend: healthy
Frontend: healthy
Database: healthy (pgvector/pgvector:0.8.6-pg18)
Redis: healthy (redis:8.2.9-bookworm)
Worker: healthy (Celery)

## Overall

PASS

## Automated Tests

pytest: 21 passed, 0 failed
Ruff: Success (no issues found in 74 source files)
mypy: Success
Frontend typecheck: Success
Frontend build: Success (built in 4.13s)
npm audit: 0 vulnerabilities found
npm audit --omit=dev: 0 vulnerabilities found

## Auth

STAFF: PASS
DOCTOR: PASS
PATIENT: PASS
ADMIN: PASS
Session: PASS (session preserved on reload)
Logout: PASS
Unauthorized access: PASS (RBAC routes correctly block unauthorized roles)

## Staff

Patient: PASS
Create/Edit: PASS (Created TEST_QA_Patient_First TEST_QA_Patient_Last)
History: PASS
Medication: PASS
Study: PASS (Created routine CR study)
Clinical: PASS
Lab: PASS
Documents: PASS
DICOM: PASS (Uploaded valid test.dcm successfully)

## Doctor

Worklist: PASS
Study: PASS
Viewer: PASS
AI: PASS (Mock results displayed)
Hermes: PASS (Mock reasoning displayed)
ACCEPT: PASS
EDIT: PASS
REJECT: PASS
ADD: PASS

## Reports

Draft: PASS
Revision: PASS
Amendment: PASS
Sign: PASS
Immutability: PASS
Release: PASS

## Patient

Dashboard: PASS
Studies: PASS
Released Reports: PASS (Released report visible without internal AI/doctor data)
Report Detail: PASS
Ownership: PASS
Unreleased protection: PASS

## Admin

Dashboard: PASS
Users: PASS
Multi-role: PASS
Permissions: PASS
AI Jobs: PASS
Worker History: PASS
Audit: PASS

## DICOM Viewer

Render: PASS
Zoom: PASS
Pan: PASS
Window/Level: PASS
Invert: PASS
Reset: PASS
AI Overlay: PASS
Doctor Annotation: PASS
Fallback without AI: PASS
Fallback without Hermes: PASS

## Route Audit

Total routes: 28
Working: 28
Partial: 0
Broken: 0
Missing: 0

## API / Security

RBAC: PASS
Ownership: PASS
AI Result immutability: PASS
Signed report immutability: PASS
Direct forbidden requests: PASS

## Worker

AI jobs: PASS (Consumed correctly)
Hermes jobs: PASS (Consumed correctly)
Restart: PASS
Retry: PASS

## Database

Alembic current: 0004_evidence_category (head)
Alembic heads: 0004_evidence_category (head)
Persistence: PASS (Patient records persist after Postgres container restart)

## Browser

Console errors: None blocking
Network failures: None blocking

## E2E

Staff: PASS
AI: PASS
Hermes: PASS
Doctor: PASS
Report: PASS
Patient: PASS
Admin: PASS

## Bugs Found

None.

## Remaining Issues

None.

## FINAL DECISION

MEDVISION WEB TEST PASS


## Real AI continuation — 2026-09-23

The fresh Chrome workflow used the trained DenseNet121 baseline (14 outputs) through the real Celery/HTTP service, with independently mock Hermes. It created clinical/lab/DICOM data, persisted 14 real findings and heatmaps, exercised Doctor ACCEPT/EDIT/REJECT/ADD, signed and released a report, checked correct-patient access and other-patient denial, and inspected Admin jobs/audit.

Evidence: verification/real-ai/final-browser-e2e.json. Historical mock rows remain identified as mock; no historical result was rewritten. UI score language distinguishes radiographic model scores from calibrated disease probabilities. Patient internal AI/review/heatmap calls return 403.

Viewer alignment is numerically checked at six reference points during zoom/pan/window-level/invert/reset; additional browser.json checks resize and a confirmed 90-degree Cornerstone presentation rotation. Maximum observed error is below 0.00008 CSS pixel. Class switching verifies actual PNG SHA-256 against its finding's persisted artifact, including legitimate all-zero CAMs. Original DICOM and manual controls remain available with AI service stopped; service was restored.

Backend: 28 pytest tests, Ruff, mypy (74 source files) PASS. Frontend typecheck/build PASS; full and production npm audits report zero vulnerabilities. AI source tests: 20 PASS, including malformed metadata, missing/corrupt checkpoint, input rejection, unavailable GPU, simulated OOM and CAM failure. CPU/CUDA measurements and final image verification are recorded in AI-INFERENCE-BENCHMARK.md.

This is engineering/demo verification on synthetic data. Clinical status remains NOT_CLINICALLY_VALIDATED.
