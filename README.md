# MEDVISION AI PLATFORM

MedVision Web supports the study workflow from patient/clinical intake and DICOM upload through external AI/Hermes results, independent doctor review, versioned reports, signing and release to the patient's portal.

React/TypeScript/Vite/MUI frontend; FastAPI/SQLAlchemy modular monolith; PostgreSQL/pgvector; Redis/Celery. AI inference and Hermes reasoning remain external services.

## Start development

Follow [SETUP.md](SETUP.md) to configure private credentials, build/start Compose and explicitly seed development accounts. Open http://localhost:5173/login. Swagger is at http://localhost:8000/docs.

The standalone demo uses visibly marked development adapters. An optional real model service is now integrated; clinical validation remains separate.

## Hermes M1–M3 local handoff (no Plus account required)

For the nonclinical Hermes Agent integration demo, clone this repository and use
Python **3.11.15**, `git`, and **uv 0.9.30**. The bootstrap fetches the exact
public Hermes upstream commit into this clone's ignored `.runtime/` directory
and installs dependencies from its verified `uv.lock`; no separate
`Medvision_AI` checkout or existing Mac virtual environment is needed.

```sh
git clone --branch Huy_hermes --single-branch \
  https://github.com/medvision-pbl6/medvision-pbl6.git
cd medvision-pbl6
./scripts/bootstrap-hermes-local.sh
./scripts/hermes-local.sh case-v2 handoff-smoke
```

The smoke runs four synthetic fixtures through the pinned Agent using an
in-memory transport. It does not read SIWC credentials or call a live model.
Generated JSON is under `.runtime/hermes-case-v2/handoff-v1/`; tracked schemas
and sanitized examples are under [hermes/contracts/v1](hermes/contracts/v1).
See the [integration handoff](hermes/docs/HERMES_WEB_INTEGRATION_HANDOFF.md) for
typed statuses and backend/frontend responsibilities. Mock results remain
excluded from production EvidenceSets, and both clinical provider gates remain
closed.

For an **opt-in, single-study synthetic E2 demo in the doctor's Web page** using
the owner's saved SIWC Plus session, see [Hermes E2 Web demo](docs/HERMES-E2-SYNTHETIC-WEB-DEMO.md).
It is isolated from clinical Hermes assessments and patient reports.

## Current status

The MVP workflow was initially verified with development mocks. The E2 Chrome workflow now uses real image inference, blocks clinical Hermes, and continues through independent doctor review and report release. See [MVP checklist](docs/MVP-CHECKLIST.md), [verification report](docs/verification/MVP-HANDOFF.md) and [changelog](docs/CHANGELOG.md).

Framework versions remain locked in [the stack guide](docs/02-TECH-STACK.md). Targeted transitive security overrides are documented in [ADR-0007](docs/adr/ADR-0007-TRANSITIVE-SECURITY-PATCHES.md).

Phase 01 history is preserved in the changelog. The current master execution request is archived in PROMPTS.md entry 9.

## E2 local model demo (2026-11-10)

The optional `real-ai` profile runs the team's **DenseNet121 V4 E2, 14 findings**, with class-specific Grad-CAM. From this checkout, run `./scripts/ai-service-e2.sh start`; configure `AI_PROVIDER=http`, `HERMES_PROVIDER=mock` and the E2 checkpoint SHA-256 in the private `.env`, then recreate backend/worker. A synthetic study can be checked through the Web workflow with `docker compose exec -T backend python -m scripts.verify_e2_web_workflow` and `node scripts/verify-e2-web-browser.mjs`. The mock Hermes provider is retained for mock AI studies; real E2 studies receive an explicit Hermes clinical gate and proceed through doctor review without a Hermes assessment. See [setup](SETUP.md), [E2 integration details](docs/REAL-AI-INTEGRATION.md) and [quality limits](docs/AI-QUALITY-GATE.md). This development result does not establish clinical validation.

## Hospital workflow (2026-09-25)

The primary product flow is now **Patient → Encounter → Care Workflow**. A Study is an imaging component under an Encounter, while existing standalone Studies remain compatible. Role workspaces cover reception, doctor queues/consultation, laboratory, imaging, cashier, pharmacy, inpatient bed assignment, patient guidance and hospital administration.

Read [Hospital workflow](docs/HOSPITAL-WORKFLOW.md), [queue design](docs/QUEUE-DESIGN.md), [encounter state machine](docs/ENCOUNTER-STATE-MACHINE.md) and [role permissions v2](docs/ROLE-PERMISSIONS-V2.md).
