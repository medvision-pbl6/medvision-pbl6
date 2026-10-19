# Post-audit business-logic hardening — 2026-10-20

This document records the implemented slices from
`HOSPITAL-WORKFLOW-AUDIT-2026-10.md`. It is a progress report, not a claim that
all audit findings are closed.

## Implemented

### A-01: diagnostic cross-access and invalid routing

`hospital/care_routes.py` now validates each diagnostic operation on the
server. A non-admin result writer must have the role matching the service
category (`LAB_STAFF` for laboratory and `IMAGING_STAFF` for imaging) and an
active `StaffAssignment` for the item's destination room. The same scope check
protects start, result entry, laboratory attachment upload, and creation of an
imaging study.

Order creation now rejects inactive services, non-diagnostic categories, and a
destination room that is inactive, has the wrong room type, or belongs to a
department other than the service's configured department.

### A-03: payment amount

The current billing contract represents a single, full settlement. Payment now
requires the exact pending invoice total. It therefore rejects both
underpayment and overpayment until a separately designed partial-payment or
credit/refund workflow exists. The invoice row remains locked while payment is
processed.

### Reception read-only patient lookup

`GET /reception/patients/{patient_id}/summary` gives users with
`encounters.read` a minimum-necessary reception projection: identity/contact
data, masked CCCD and BHYT, and recent encounter summaries. It excludes raw
CCCD, raw BHYT, medication, and medical history. Each view is audited.

The temporary reception workspace page `/reception/patients` provides a search
and detail view for test and reception use.

## Regression evidence

- `docker compose exec -T backend pytest tests/test_hospital_workflow.py -q`:
  **3 passed**.
- Targeted Ruff and mypy: **PASS**.
- `npm.cmd run typecheck` and `npm.cmd run build` in `frontend`: **PASS**.

The test covers an invalid LAB destination, an imaging user attempting a LAB
item, a correctly assigned LAB user, overpayment, and the masked reception
summary. It uses the existing disposable `medvision_test_*` database fixture.

## Remaining work

- Apply fail-closed room assignment consistently to every room-scoped queue
  operation, with staff assignments seeded/configured for development flows.
- Add the reciprocal LAB-to-imaging regression and queue-read scope filtering.
- Add CCCD normalization, duplicate conflict handling, and a migration only
  after the existing database has been inspected for duplicate identifiers.
  BHYT remains non-unique because its business uniqueness policy is not yet
  approved.
- Add an isolated Compose Browser-E2E project and run all scenarios against
  synthetic data only.
- Run the complete backend suite after the remaining slices are integrated.
