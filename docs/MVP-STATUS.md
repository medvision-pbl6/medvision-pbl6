# MVP Status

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
