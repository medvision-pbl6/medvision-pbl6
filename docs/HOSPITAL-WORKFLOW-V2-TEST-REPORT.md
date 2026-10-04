# Hospital Workflow V2 test report

Date: 2026-09-26

| Check | Result |
| --- | --- |
| Backend pytest | PASS — 30 tests |
| Hospital integration tests | PASS — outpatient, temporary-password gate, priority/privacy, CDS mock, lab attachment, multiple medicines, admission assignment/transfer/discharge |
| Ruff | PASS |
| mypy | PASS — 84 source files |
| Frontend typecheck | PASS |
| Frontend production build | PASS |
| npm audit | PASS — 0 vulnerabilities |
| Alembic current/heads | PASS — `0010_workflow_v2 (head)` |
| Docker services | PASS — backend/PostgreSQL/Redis/real AI healthy; frontend/worker/pgAdmin running |
| Existing real-AI browser E2E | PASS — real Celery result, 14 findings/heatmaps, viewer alignment, AI-down fallback, mock Hermes, doctor review, patient isolation/release, admin audit, zero browser exceptions |
| Hospital V2 workspaces/mobile display | PASS — all operational roles, patient guidance/notifications, public queue at 390 px, zero browser exceptions |
| Hospital V2 full browser E2E | PASS — registration through pharmacy plus emergency priority, admission/bed transfer/discharge and negative RBAC |

Browser evidence is reproducible with `scripts/verify-hospital-workflow-v2.mjs` and `scripts/verify-hospital-workflow-v2-full.mjs`. The mobile public-display capture is stored at `docs/verification/hospital-v2/public-queue-mobile.png`.

Known nonblocking warnings: Vite reports large viewer/main chunks and browser externalization of the transitive `url` module; Starlette emits two upstream TestClient deprecation warnings. Clinical Decision Support remains an explicitly labelled deterministic development mock. Real DenseNet chest X-ray inference and mock Hermes boundaries are unchanged.
