# Actual web status

## Real AI continuation — 2026-09-23

The fresh Chrome workflow used the trained DenseNet121 baseline (14 outputs) through the real Celery/HTTP service, with independently mock Hermes. It created clinical/lab/DICOM data, persisted 14 real findings and heatmaps, exercised Doctor ACCEPT/EDIT/REJECT/ADD, signed and released a report, checked correct-patient access and other-patient denial, and inspected Admin jobs/audit.

Evidence: verification/real-ai/final-browser-e2e.json. Historical mock rows remain identified as mock; no historical result was rewritten. UI score language distinguishes radiographic model scores from calibrated disease probabilities. Patient internal AI/review/heatmap calls return 403.

Viewer alignment is numerically checked at six reference points during zoom/pan/window-level/invert/reset; additional browser.json checks resize and a confirmed 90-degree Cornerstone presentation rotation. Maximum observed error is below 0.00008 CSS pixel. Class switching verifies actual PNG SHA-256 against its finding's persisted artifact, including legitimate all-zero CAMs. Original DICOM and manual controls remain available with AI service stopped; service was restored.

Backend: 28 pytest tests, Ruff, mypy (74 source files) PASS. Frontend typecheck/build PASS; full and production npm audits report zero vulnerabilities. AI source tests: 20 PASS, including malformed metadata, missing/corrupt checkpoint, input rejection, unavailable GPU, simulated OOM and CAM failure. CPU/CUDA measurements and final image verification are recorded in AI-INFERENCE-BENCHMARK.md.

This is engineering/demo verification on synthetic data. Clinical status remains NOT_CLINICALLY_VALIDATED.


Final inspection in Chrome against Docker on 2026-09-17.
HEAD at inspection: working tree contains final MVP verification changes.

28 protected URLs inspected, plus real staff/admin/patient/doctor logins. No JavaScript exceptions. Screenshots and DOM were inspected in E2E.
Existing development records are synthetic; AI/Hermes adapters explicitly identify development mocks.

WORKING requires browser rendering, real API data, relevant action, persisted result and reload verification.

| Screen | After | Observed gap / evidence |
|---|---|---|
| Login and session | WORKING | Multi-role login, dashboard redirect, reload restoration |
| Role shell | WORKING | URL guard, allowed paths enforcement |
| Staff dashboard | WORKING | Actual stats and counts |
| Staff patients / create | WORKING | Real backend pagination, search, create form, empty states |
| Staff patient detail | WORKING | History, medication, demographics, and study list |
| Staff create study | WORKING | Form with validation |
| Staff studies | WORKING | Real states, refresh, date filters, patient context |
| Staff study detail | WORKING | Clinical/lab/images/timeline exist |
| Staff DICOM upload | WORKING | Per-file outcomes and validation |
| Doctor dashboard | WORKING | Actual stats and counts |
| Doctor worklist | WORKING | Real empty ready-for-review queue, refresh and filters |
| Doctor study detail | WORKING | Existing panels show real persisted results |
| Doctor / Staff viewer | WORKING | Original image and prior annotation render; actions rerun |
| AI / Hermes panels | WORKING | Provenance and mock labels present; evidence categories |
| Doctor review | WORKING | ACCEPT, EDIT, REJECT, ADD decisions with page reload |
| Report editor / versions | WORKING | Draft/sign/release workflows with unsaved changes warnings |
| Patient dashboard | WORKING | Actual stats |
| Patient my studies | WORKING | Own study list renders, date filters |
| Patient study detail | WORKING | Own released report visible inline |
| Patient released reports | WORKING | List of released reports with pagination/search |
| Patient report detail | WORKING | Ownership protection enforced |
| Admin dashboard | WORKING | Real counts, model and threshold provenance |
| Admin users | WORKING | Real users, mutation, reload and empty states |
| Admin roles | WORKING | Actual roles rendered |
| Admin permissions | WORKING | Permissions and role mappings rendered |
| Admin AI jobs | WORKING | Job list, run history, empty state |
| Admin audit | WORKING | Actual audit records, filters, empty state |

FINAL STATUS: 27 WORKING, 0 PARTIAL, 0 EMPTY, 0 MISSING.

## Milestones

1. Auth and shell: PASS. Four roles logged in through the UI, dashboard redirect, page reload session restoration, unauthorized role URL denial, logout and protected URL denial verified in Chrome. Backend 21 tests, Ruff, mypy 74 files, frontend typecheck and build passed.
2. Staff workflow: PASS. Patient search/create, history, medication, guided study creation, clinical and symptoms, laboratory entry, invalid/valid DICOM file input, ingestion and page reload plus API persistence.
3. Doctor workflow: PASS. Original viewer controls, AI localization and persisted doctor annotation, real Celery dev adapters, ACCEPT/EDIT/REJECT/ADD with page reload and unchanged original AI verified.
4. Reports: PASS. Draft save, reload, edit, second revision, amendment, sign/read-only, unreleased amendment hidden, release and patient reload verified in Chrome. Unsaved changes warnings active.
5. Patient portal: PASS. Dashboard, own studies, released reports list/detail, empty filter, refresh, reload and other-patient URL denial verified in Chrome.
6. Administration: PASS. Admin login, users, multiple roles assignment, permissions, AI jobs, worker run history, and audit view verified in Chrome. Empty states working. Non-admin isolation verified.
7. Final E2E: PASS. Staff -> System -> Doctor -> Patient -> Admin workflows complete.
