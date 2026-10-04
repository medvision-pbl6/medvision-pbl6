# MedVision Hospital Workflow V2 implementation prompt

```text
You are continuing the existing MedVision Web Platform repository.

OBJECTIVE

Correct the operational workflow so the product follows a real role-based hospital visit:

Reception identifies/registers Patient
→ creates Encounter and completes intake
→ routes to consultation queue
→ Patient receives destination and queue guidance
→ Doctor performs initial consultation
→ optional clinical decision support
→ Doctor selects diagnostic orders
→ Lab/Imaging performs and verifies results
→ Encounter returns to the primary doctor
→ Doctor finalizes diagnosis and chooses outpatient treatment or admission
→ outpatient billing/payment
→ pharmacy item confirmation
→ encounter completion.

READ FIRST

- AGENTS.md
- README.md
- SETUP.md
- PROMPTS.md
- docs/README.md
- docs/02-TECH-STACK.md
- docs/03-ARCHITECTURE.md
- docs/04-DEVELOPMENT-GUIDE.md
- docs/06-DATABASE-GUIDELINES.md
- docs/07-API-CONVENTIONS.md
- docs/08-SECURITY-RULES.md
- docs/HOSPITAL-WORKFLOW-V2-PLAN.md
- docs/HOSPITAL-WORKFLOW.md
- docs/ENCOUNTER-STATE-MACHINE.md
- docs/ROLE-PERMISSIONS-V2.md
- docs/CHANGELOG.md

Inspect actual git status, migrations, backend routes/models/tests, frontend role routes, and the running application before changing code. Preserve current uncommitted work. Do not reset, overwrite old migrations, commit, or push automatically.

ARCHITECTURE RULES

- Patient is the longitudinal identity.
- Encounter is one visit and is the care-workflow aggregate.
- Study remains the imaging aggregate under a DiagnosticOrderItem.
- Keep React, TypeScript, MUI, TanStack Query, FastAPI, SQLAlchemy, PostgreSQL, Redis/Celery, Cornerstone, current auth/audit, real DenseNet121, and report workflow.
- Do not add a duplicate framework or change locked dependency versions without explicit justification and documentation.
- Keep backend transitions and authorization authoritative.
- Add new migrations; never edit historical migrations.
- Preserve all existing working functionality.

SECURITY AND CLINICAL SAFETY

- Add a readable unique username if required, while preserving email login compatibility.
- Never use medical code, CCCD, phone, BHYT number, or date of birth as a password.
- Provision a random one-time password, display it once, and enforce password change at the backend before clinical APIs are available.
- CCCD-to-BHYT lookup must use an authorized configured adapter. If none exists, support clearly labelled manual verification and do not fake a result.
- DenseNet121 is only for supported chest radiographs. Do not use it for symptom-to-disease analysis.
- Put general clinical decision support behind a typed external provider interface. Do not implement model/Hermes internals in this Web repository.
- A development mock or rules provider must be visibly labelled and must not claim clinical probability.
- Store provider/model/ruleset version, inputs/provenance, timestamp, output, limitations, and score semantics. Keep the result immutable.
- Only the doctor creates final diagnoses, diagnostic orders, prescriptions, care instructions, and admission decisions.
- AI/CDS result, Doctor Review, Diagnosis, and Treatment are separate concepts.
- The system may recommend a bed, but inpatient staff must explicitly confirm assignment under a database lock.

IMPLEMENT IN THIS ORDER

PHASE A — WORKFLOW CONTRACT AND CORRECTNESS

1. Compare current behavior with docs/HOSPITAL-WORKFLOW-V2-PLAN.md.
2. Update state-machine/API documentation before changing transitions.
3. Correct queue calculations for current serving, people ahead, priority, called, skipped, transfer, and concurrent call-next requests.
4. Add tests for allowed/rejected encounter and queue transitions.

PHASE B — RECEPTION AND IDENTITY

1. Replace the fragmented reception page with a guided stepper:
   Find patient → Patient details → Visit details → Route → Review/Complete.
2. Search code/name/phone/CCCD/BHYT and warn about possible duplicates.
3. New patient form includes basic identity, contact, address, emergency contact, CCCD, insurance, and portal account result.
4. Returning patient reuses the stored record and starts a new encounter.
5. Intake records reason, reported symptoms, duration, notes, priority, insurance, department, and room.
6. Complete intake atomically creates the first queue ticket and patient notification.

PHASE C — PATIENT GUIDANCE AND QUEUES

1. Patient Today shows department, floor, room, directions, ticket, currently served ticket, people ahead, and localized status.
2. Keep an explicit opt-in call sound and play it once per call event.
3. Add a ticket-only public waiting-room view with no PHI.
4. Use a shared backend queue projection so staff and patient views cannot disagree.

PHASE D — DOCTOR WORKSPACE AND DECISION SUPPORT

1. Build a coherent encounter workspace with patient summary/history, intake, vitals, symptoms, organ-system findings, timeline, decision support, orders, results, diagnosis, treatment, and disposition.
2. Support one or more organ systems and structured findings.
3. Add a ClinicalDecisionSupportClient boundary and immutable run/results only if no equivalent boundary exists.
4. Show ranked suggestions as development matching scores unless validated probability semantics are available.
5. Suggestions may propose tests, but the doctor explicitly chooses every order.
6. Manual workflow must continue when the provider is unavailable.

PHASE E — LAB/IMAGING AND RETURN

1. Order builder supports service search, clinical question, instructions, priority, destination, and multiple items.
2. Create independent queue work for each destination.
3. Lab results support structured value/unit/reference/flag/notes plus authorized attachments.
4. Imaging continues to use linked Study/DICOM/viewer/real chest AI/doctor review/report.
5. Return to the assigned primary doctor only after all required items are verified.

PHASE F — FINAL DISPOSITION

1. Reconsultation shows all evidence in one timeline and can create more orders.
2. Doctor may choose a suggested diagnosis or enter a different diagnosis.
3. Prescription UI supports multiple medication rows: name, strength, form, route, dose, frequency, duration, quantity, instructions, notes.
4. Care instructions include activity, diet, follow-up, warning signs, and notes.
5. Outpatient completion creates billing; payment routes to pharmacy if needed; pharmacy confirms every item before encounter completion.
6. Admission creates a handoff to inpatient staff; recommend compatible beds but require explicit confirmation.

PHASE G — UI, VIETNAMESE, AND ACCESSIBILITY

1. Use a bright hospital theme with light surfaces, medical blue/teal accents, and strong contrast.
2. Patient screens use at least 18 px body text, large headings, and 44–48 px controls.
3. Translate all states, priorities, roles, actions, validation errors, tables, and empty states. Vietnamese mode must never show raw enum values.
4. Break giant pages into feature components; do not replace APIs with frontend mock data.
5. Add loading, empty, error, retry, forbidden, unavailable-service, and success feedback.

TESTING AND ACCEPTANCE

After every phase run relevant pytest, Ruff, mypy, frontend typecheck/build, and focused browser tests.

Final browser E2E must cover:

- returning outpatient without diagnostics;
- new patient with portal account and mandatory password change;
- lab plus imaging plus supported real chest AI plus return consultation;
- final diagnosis, multiple medicines, payment, item-confirmed dispensing, completion;
- severe case with admission and staff-confirmed bed;
- AI/Hermes/CDS unavailable with manual completion;
- RBAC, patient ownership, duplicate/concurrent queue calls, invalid transitions, and occupied bed denial.

Verify fresh migration and upgrade from the current revision. Do not declare completion from unit tests alone. Capture actual browser/runtime evidence and update docs/CHANGELOG.md.

REPORT FORMAT

# MEDVISION HOSPITAL WORKFLOW V2 REPORT

Implemented phases:
Workflow verified:
Role-by-role result:
AI/CDS provider and limitations:
Security checks:
Backend tests/Ruff/mypy:
Frontend build/typecheck:
Browser E2E:
Migration verification:
Files changed:
Remaining issues:
Final status: COMPLETE / PARTIAL / BLOCKED

Do not call the workflow complete while any required role path exists only as a static screen or unverified API.
```
