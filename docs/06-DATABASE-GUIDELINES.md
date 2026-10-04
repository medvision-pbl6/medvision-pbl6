# Database Guidelines

## Core Principles

1. **PostgreSQL is the source of truth** for the MedVision Web Platform.
2. **All schema changes must go through Alembic migrations.** Never modify the production schema manually via SQL.
3. **Migration history is immutable.** Do not modify or delete migrations that have already been applied.
4. **DICOM binary data must NOT be stored in relational tables.** PostgreSQL stores metadata and references only. Binary files go to the Storage layer.
5. **pgvector extension** is enabled for future vector/embedding data (AI embeddings, similarity search).

## Development Workflow

### Inspecting Data
- Use **pgAdmin** (via `docker compose --profile tools up -d`) to browse and edit development data.
- Direct SQL via `docker compose exec postgres psql -U medvision -d medvision`.

### Creating Migrations
```bash
docker compose exec backend alembic revision --autogenerate -m "short description"
```

### Applying Migrations
```bash
docker compose exec backend alembic upgrade head
```

### Viewing Current State
```bash
docker compose exec backend alembic current
docker compose exec backend alembic history
```

## Auto-Migration (DEV Only)

In development, `alembic upgrade head` runs automatically before the backend starts. This is a convenience feature and **NOT** a production deployment policy.

## Phase 01 Status

- Database connection: ✅ established
- Alembic infrastructure: ✅ configured
- pgvector extension: ✅ enabled via initial migration
- **Business schema (Patient, Study, User, etc.): NOT YET DESIGNED** — will be created in Phase 02.

## Naming Conventions

- Table names: `snake_case`, plural (e.g., `patients`, `studies`)
- Column names: `snake_case`
- Index names: `ix_<table>_<column>`
- Foreign key names: `fk_<table>_<column>_<ref_table>`
- Unique constraint names: `uq_<table>_<column>`
## Hospital workflow tables

Migrations 0006_hospital_workflow and 0007_hospital_catalog add normalized hospital tables without modifying earlier migrations. Core groups are structure/catalogs, encounters/events, queues, orders/results, diagnosis/treatment, billing/pharmacy, admission and notifications. Study links are nullable for backward compatibility.

encounter_events uses the existing immutable mutation guard. State changes and domain records are committed with AuditLog entries. Do not store the workflow in a JSON status blob or update Encounter status outside hospital.state_machine.