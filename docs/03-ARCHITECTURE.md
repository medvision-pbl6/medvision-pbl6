# Architecture

## System Overview

```
┌─────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│   React SPA     │────▶│  FastAPI Backend  │────▶│   PostgreSQL     │
│   (Frontend)    │     │  (API Server)     │     │   + pgvector     │
│   Port: 5173    │     │  Port: 8000       │     │   Port: 5432     │
└─────────────────┘     └──────────────────┘     └──────────────────┘
                              │    │    │
                              │    │    │
                    ┌─────────┘    │    └─────────┐
                    ▼              ▼              ▼
             ┌───────────┐  ┌───────────┐  ┌───────────┐
             │   Redis   │  │ AI Service│  │  Hermes   │
             │  (Cache/  │  │ (External)│  │ (External)│
             │   Broker) │  │           │  │           │
             │ Port:6379 │  │ Port:8001 │  │ Port:8002 │
             └───────────┘  └───────────┘  └───────────┘
```

## Core Principles

1. **Backend is the authoritative source** of all business data.
2. **PostgreSQL is the source of truth** for the Web Platform.
3. **Frontend never accesses PostgreSQL directly** — it only communicates via Backend API.
4. **AI Result is immutable** — once written by AI Service, it must not be overwritten.
5. **Doctor Review is separate from AI Result** — doctors annotate, they do not modify AI output.
6. **Hermes Assessment is separate from AI Result** — Hermes provides reasoning independently.
7. **Final Report is separate from Hermes Draft** — the final report is a doctor-approved artifact.
8. **AI/Hermes failures must not break the Web Platform** — graceful degradation is required.

## Boundaries

### Frontend ↔ Backend
- Frontend communicates exclusively via REST API (`/api/v1/...`).
- Frontend role checks are for UX only; backend authorization is authoritative.
- Server state is managed via TanStack Query; client-only UI state via Zustand.

### Backend ↔ Database
- SQLAlchemy ORM with async sessions.
- Schema changes exclusively through Alembic migrations.
- DICOM binaries are NOT stored in PostgreSQL — only metadata/references.

### Backend ↔ Storage
- Storage abstraction layer for files (DICOM, reports, artifacts).
- Development uses local filesystem (`./storage/dev` → `/data/medvision-storage`).
- Production will use object storage (MinIO/S3).

### Backend ↔ AI Service
- Backend sends analysis requests to AI Service via HTTP.
- AI Service returns results; backend stores them as immutable records.
- Backend does NOT implement AI inference logic.

### Backend ↔ Hermes
- Backend sends context to Hermes via HTTP.
- Hermes returns clinical reasoning/assessments.
- Backend does NOT implement Hermes reasoning internals.

### Backend ↔ Redis
- Redis serves as cache layer and Celery job broker.
- No business-critical data stored solely in Redis.

## Configuration
- All secrets and config via environment variables (pydantic-settings).
- No hard-coded URLs, passwords, or infrastructure config in source code.
- CORS origins explicitly configured per environment.
## Encounter-centered hospital workflow

Encounter is the aggregate root for a hospital visit. Reception, QueueTicket, DiagnosticOrder/Item, Diagnosis, Prescription, Invoice, PharmacyDispense and Admission reference that visit. Study remains its own imaging aggregate and has nullable links to Encounter and DiagnosticOrderItem so legacy Studies continue to work.

The modular-monolith boundary is app.modules.hospital. It owns orchestration and normalized hospital records but calls the existing imaging/AI/review/report modules rather than duplicating them. External DenseNet121 and Hermes boundaries are unchanged. See HOSPITAL-WORKFLOW.md and ENCOUNTER-STATE-MACHINE.md.