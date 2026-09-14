# MEDVISION AI PLATFORM

MedVision Web supports the study workflow from patient/clinical intake and DICOM upload through external AI/Hermes results, independent doctor review, versioned reports, signing and release to the patient's portal.

React/TypeScript/Vite/MUI frontend; FastAPI/SQLAlchemy modular monolith; PostgreSQL/pgvector; Redis/Celery. AI inference and Hermes reasoning remain external services.

## Start development

Follow [SETUP.md](SETUP.md) to configure private credentials, build/start Compose and explicitly seed development accounts. Open http://localhost:5173/login. Swagger is at http://localhost:8000/docs.

The standalone demo uses visibly marked development adapters. Real-service compatibility and clinical validation are separate work.

## Current status

The MVP workflow has been verified through backend integration tests and Chrome with real Celery workers using development mock adapters. See [MVP checklist](docs/MVP-CHECKLIST.md), [verification report](docs/verification/MVP-HANDOFF.md) and [changelog](docs/CHANGELOG.md).

Framework versions remain locked in [the stack guide](docs/02-TECH-STACK.md). Targeted transitive security overrides are documented in [ADR-0007](docs/adr/ADR-0007-TRANSITIVE-SECURITY-PATCHES.md).

Phase 01 history is preserved in the changelog. The current master execution request is archived in PROMPTS.md entry 9.
