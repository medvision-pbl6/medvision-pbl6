# Actual Web status — Hospital Workflow V2

Updated: 2026-09-26

## Implemented and runtime-verified

- Backend-enforced one-time password restriction; only profile and password change remain available before the change.
- Accent-free generated patient username, random suffix, one-time password, and compatible username-or-email login.
- Seven-step reception wizard covering search/create, manual BHYT, encounter, symptoms, department/room, review, and queue issue.
- Priority queue projection using actual called/in-service tickets, people-ahead, skip confirmation, reason-required transfer, notifications, and a privacy-safe public display.
- Patient next-step guidance, diagnostic checklist, structured inpatient/bed/discharge card, timestamped notifications, read state, and opt-in one-shot sound.
- Doctor summary, medical history/current medicines, previous encounters, event timeline, consultation editor, per-item order builder, results, diagnosis, multi-medicine treatment, and admission request.
- Persisted immutable Clinical Decision Support runs behind a protocol boundary. The provider is explicitly labelled `DEVELOPMENT MOCK`, returns catalog service codes, does not report fake probabilities, and never replaces the doctor's decision.
- Lab PDF/JPEG/PNG attachment persistence with MIME/signature/size checks, checksum, authorization, and authenticated browser download.
- Cashier call/start/payment workflow with invoice lines, payment method/reference/note, and backend rejection before service starts.
- Per-medicine pharmacy confirmation and encounter completion.
- Suggested inpatient bed, explicit locked assignment, transfer, discharge timestamp, and bed availability updates.
- Bright accessible-size theme, hospital image on login/reception, and responsive public queue display.
- Central Vietnamese/English workflow, priority, category, CDS level, and payment labels; Vietnamese operational copy no longer exposes raw enum values.
- Existing Encounter → DiagnosticOrderItem → Study → DICOM → real DenseNet121 → Grad-CAM chain remains operational. AI result, CDS suggestion, and doctor diagnosis remain separate records and responsibilities.

## Verification

- 30 backend tests pass; Ruff and mypy pass.
- Frontend typecheck, production build, and npm audit pass.
- Alembic is at `0010_workflow_v2 (head)` without modification of historical migrations.
- Focused role/mobile browser verification passes without browser exceptions.
- Full browser-driven API/UI workflow passes from reception through diagnostics, payment and pharmacy, plus emergency priority, admission, bed transfer/discharge, and RBAC denial.
- The fresh real-AI browser E2E remains passing with real Celery execution, findings/heatmaps, viewer controls/fallback, doctor review, report release, patient isolation, and audit.

## Intentional limits

- Clinical Decision Support is a deterministic development mock, not a clinical model or calibrated probability system.
- Hermes remains mock-only.
- Vite warns about large imaging-viewer chunks; this is a performance follow-up and does not block the verified workflow.
- Starlette/AnyIO emit two upstream test deprecation warnings.

See [manual testing](HOSPITAL-WORKFLOW-V2-MANUAL-TEST.md) and [verification report](HOSPITAL-WORKFLOW-V2-TEST-REPORT.md).
