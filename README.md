# MEDVISION AI PLATFORM

MedVision Web supports the study workflow from patient/clinical intake and DICOM upload through external AI/Hermes results, independent doctor review, versioned reports, signing and release to the patient's portal.

React/TypeScript/Vite/MUI frontend; FastAPI/SQLAlchemy modular monolith; PostgreSQL/pgvector; Redis/Celery. AI inference and Hermes reasoning remain external services.

## Start development

Follow [SETUP.md](SETUP.md) to configure private credentials, build/start Compose and explicitly seed development accounts. Open http://localhost:5173/login. Swagger is at http://localhost:8000/docs.

The standalone demo uses visibly marked development adapters. An optional real model service is now integrated; clinical validation remains separate.

## Current status

The MVP workflow was initially verified with development mocks and now also has a fresh real-AI / mock-Hermes Chrome workflow. See [MVP checklist](docs/MVP-CHECKLIST.md), [verification report](docs/verification/MVP-HANDOFF.md) and [changelog](docs/CHANGELOG.md).

Framework versions remain locked in [the stack guide](docs/02-TECH-STACK.md). Targeted transitive security overrides are documented in [ADR-0007](docs/adr/ADR-0007-TRANSITIVE-SECURITY-PATCHES.md).

Phase 01 history is preserved in the changelog. The current master execution request is archived in PROMPTS.md entry 9.

## Real AI integration (2026-09-23)

The optional real-ai profile connects the team's **DenseNet121 baseline, 14 findings**, with real class-specific Grad-CAM. AI_PROVIDER=http and HERMES_PROVIDER=mock are independent. Existing mock development remains available. See [real AI setup and contract](docs/REAL-AI-INTEGRATION.md), [model audit](docs/AI-MODEL-AUDIT.md), [benchmark](docs/AI-INFERENCE-BENCHMARK.md) and [quality gate](docs/AI-QUALITY-GATE.md). Engineering verification does not establish clinical validation.

## Hospital workflow (2026-09-25)

The primary product flow is now **Patient → Encounter → Care Workflow**. A Study is an imaging component under an Encounter, while existing standalone Studies remain compatible. Role workspaces cover reception, doctor queues/consultation, laboratory, imaging, cashier, pharmacy, inpatient bed assignment, patient guidance and hospital administration.

Read [Hospital workflow](docs/HOSPITAL-WORKFLOW.md), [queue design](docs/QUEUE-DESIGN.md), [encounter state machine](docs/ENCOUNTER-STATE-MACHINE.md) and [role permissions v2](docs/ROLE-PERMISSIONS-V2.md).