# MedVision Hospital Workflow V2 plan

## 1. Product objective

MedVision must guide one visit from reception to a safe clinical disposition. `Patient` stores the longitudinal identity and history. `Encounter` stores one visit. Queue tickets, diagnostic orders, imaging Studies, AI results, prescriptions, invoices, dispensing, and admissions belong to or reference that encounter.

The product must remain usable when AI, Hermes, or an external insurance service is unavailable. A doctor owns every diagnosis and treatment decision.

## 2. Assessment of the current implementation

The percentages below are an acceptance-criteria estimate, not a measure of source-code volume.

| Workflow area | Current coverage | What already works | Main gap |
| --- | ---: | --- | --- |
| Patient identification and registration | 55% | Search by code/name/phone/CCCD/BHYT; basic profile; optional portal account | No guided existing/new-patient flow; no authorized CCCD-to-BHYT lookup; insurance and account creation are disconnected from the reception form |
| Encounter intake and routing | 75% | Encounter creation, priority, department/room routing, state transitions, queue ticket | Reception UI is split into unrelated cards; limited intake fields; completion is not presented as one reviewed action |
| Patient guidance and queues | 70% | Destination, floor, room, ticket, polling notification, opt-in call sound | No people-ahead value; “currently serving” is derived from the maximum sequence and can be inaccurate; no waiting-room display |
| Initial consultation | 45% | Symptoms, duration, examination, vital signs, organ system, doctor ownership | No structured problem list or differential diagnosis workspace; no clinical decision-support result |
| Diagnostic orders and results | 65% | Service catalog, lab/imaging queues, result lifecycle, linked Study, return queue | Destination and instructions are weak in the UI; result attachments and structured panels are incomplete |
| Imaging and chest X-ray AI | 90% | DICOM, viewer, real DenseNet121, Grad-CAM, immutable AI result, doctor review/report | Model is limited to supported chest radiographs and cannot be reused as general symptom-to-disease AI |
| Reconsultation and final diagnosis | 55% | Results are collected and doctor can enter diagnosis or issue more orders | No consolidated timeline/differential comparison; no validated clinical decision-support suggestions |
| Prescription and care instructions | 55% | Backend supports multiple items and care guidance | Current doctor screen submits only one medication; no medicine catalog, structured schedule, draft editing, or safety checking |
| Billing and pharmacy | 70% | Invoice, payment, pharmacy queue, item-by-item dispense confirmation, completion | Minimal cashier/pharmacy detail and patient guidance; no refund/cancel/correction flow |
| Admission | 60% | Admission request and transactionally safe explicit bed assignment | No recommendation/confirmation workflow, inpatient episode lifecycle, transfer, discharge, or inpatient billing |
| Role UI, localization, accessibility | 40% | Role routes and Vietnamese labels exist | Screens are dense and basic, raw codes remain, current dark styling conflicts with the requested bright hospital UI, and typography/navigation need work |
| Automated verification | 70% | 30 backend tests, Ruff, mypy, build/typecheck, real-AI browser E2E | No browser E2E covering the new hospital flow across all operational roles |

Overall assessment: the domain foundation and happy-path backend are about 70% of the requested direction, while the actual role-based user experience is about 50%. Combined product readiness for this requested workflow is approximately 60%. The architecture direction is usable; the workflow UI and clinical decision-support scope need correction before adding more isolated features.

## 3. Canonical role workflow

### 3.1 Receptionist: identify, register, open the visit

1. Ask whether the patient has visited before.
2. Search first by patient code, phone, CCCD, BHYT number, and normalized name plus date of birth. Show possible duplicates before allowing creation.
3. For a new patient, collect identity, contact, address, emergency contact, CCCD, and insurance details. CCCD-to-BHYT lookup is available only through an authorized configured adapter; otherwise staff records and verifies it manually.
4. Create a portal account automatically unless the patient declines or lacks a usable login channel.
5. Generate a unique, readable username from the accent-free name plus a collision-safe suffix. Never use the medical code, CCCD, phone, or BHYT number as the initial password. Return a random one-time password once and require a password change before any clinical API can be used.
6. For both existing and new patients, create a new encounter and record reason for visit, symptoms reported at reception, duration, initial priority, insurance used for the visit, and notes.
7. Select the destination department and consultation room, review the intake summary, then choose **Complete intake**. The server performs routing and ticket creation in one transaction.

### 3.2 Patient: follow the next action

The patient dashboard shows only the current action prominently:

- department, floor, room, directions;
- the patient's ticket number;
- number currently being served and number of people ahead;
- waiting/called/in-service state in Vietnamese;
- a visible notification and a short opt-in sound when called;
- later, directions to lab, imaging, cashier, pharmacy, or inpatient reception.

Polling is acceptable for the first version. The server remains the source of queue truth. A public waiting-room view must use ticket numbers only and expose no patient name or clinical information.

### 3.3 Doctor: initial consultation and decision support

1. The doctor calls the next patient and starts the consultation.
2. The encounter workspace shows patient summary, allergies/history, reception notes, vitals, symptoms, examination, and a timeline.
3. The doctor selects one or more organ systems and records structured findings.
4. A separate Clinical Decision Support provider may return ranked differential suggestions and suggested next tests. Every suggestion stores provider/model/ruleset version, input provenance, timestamp, explanation, limitations, and score semantics.
5. Do not display a number as “disease probability” unless the provider is calibrated and clinically validated for that use. Development or rules-based results must be labelled **development suggestion** or **matching score**.
6. DenseNet121 remains restricted to supported chest radiographs. Its output cannot serve as general symptom analysis.
7. The doctor may accept a suggestion, choose another diagnosis, write a custom differential, or ignore all suggestions. Only the doctor creates the diagnostic order.

### 3.4 Laboratory and imaging

1. Each order item has service, priority, clinical question, instructions, and destination room.
2. Completing the doctor order creates one queue ticket per required destination and updates the patient's next action.
3. Lab/imaging staff call and start their own queue item.
4. Results support structured values, units, reference ranges, flags, notes, verification, and authorized attachments. Imaging continues through Study, DICOM, viewer, supported AI, doctor image review, and released report.
5. When all required order items are verified, the server creates a priority-aware return ticket for the primary doctor/room.

### 3.5 Reconsultation, treatment, and disposition

1. The doctor sees all verified results in one timeline and may order more tests, finalize a diagnosis, or request admission.
2. Decision support may recompute suggestions from the expanded evidence, but its result remains separate and immutable.
3. Outpatient treatment supports multiple medication rows with strength, form, route, dose, frequency, duration, quantity, instructions, and notes. Care advice, diet, warning signs, and follow-up are explicit fields.
4. Suggestions for medication or care require a separately governed provider and must never be applied automatically. The doctor explicitly selects or edits every item.
5. Completing outpatient treatment creates billing items and routes the patient to cashier. Payment routes the patient to pharmacy when medication exists; otherwise it completes the encounter.
6. Pharmacy confirms every dispensed item before completing the encounter.
7. For severe disease, the doctor requests admission. The system may recommend a compatible available bed, but inpatient staff must confirm it. Bed assignment uses a transaction and lock; silent automatic assignment is unsafe under concurrent occupancy.

## 4. Implementation plan

### Phase A — freeze the contract and repair correctness

- Approve this canonical flow and update state-machine documentation.
- Correct queue projections: current ticket, currently served ticket, people ahead, and called state.
- Define cancellation, skipped, transfer, revisit, duplicate patient, and unavailable destination behavior.
- Keep `Study` as imaging under an order and `Encounter` as the visit aggregate.
- Add an ADR only for material architecture or identity changes.

Acceptance: API transition tests cover every allowed and rejected transition, priority ordering, and concurrent queue calls.

### Phase B — receptionist workspace and patient identity

- Replace the three disconnected reception cards with a stepper: **Find patient → Patient details → Visit details → Route → Review and complete**.
- Add duplicate detection and a clear existing-patient summary.
- Join insurance creation/selection/verification to intake.
- Add username login without removing existing email login; backfill safely through a new migration.
- Generate a readable unique username and a random one-time password.

Acceptance: a receptionist can complete both returning- and new-patient scenarios without navigating away or copying IDs.

### Phase C — queue and patient guidance

- Create one queue projection service shared by staff and patient endpoints.
- Add people-ahead and accurate currently-serving values.
- Add non-PHI public waiting-room endpoint/view.
- Persist notification read state and prevent repeated sound for the same call.
- Add route instructions for every destination type.

Acceptance: two browsers, one staff and one patient, show the same queue truth within the polling interval.

### Phase D — doctor encounter workspace and CDS boundary

- Split the doctor page into Patient summary, Initial assessment, Decision support, Orders, Results/timeline, Diagnosis, Treatment, and Disposition.
- Add structured organ-system findings and a working differential list.
- Define `ClinicalDecisionSupportClient` and immutable run/result records in the web repository; keep model/rules implementation in an external service.
- Show provider status, provenance, limitations, and safe fallback when unavailable.

Acceptance: doctor can finish the entire consultation with CDS unavailable; no AI output overwrites doctor data.

### Phase E — diagnostic execution and return loop

- Improve order builder with service search, destination, instructions, priority, and cost preview where permitted.
- Add structured lab result editor and secure attachments.
- Keep the existing imaging/real chest-X-ray flow linked to the order item.
- Return to the assigned primary doctor only after all required items are verified.

Acceptance: mixed lab plus imaging encounter returns exactly once to the correct consultation queue.

### Phase F — treatment, billing, pharmacy, and admission

- Implement editable multi-row prescription UI and care-instruction review.
- Add medication catalog support without silently selecting a drug.
- Show invoice breakdown and payment outcome to patient and cashier.
- Show pharmacy checklist, shortages/substitutions as explicit governed actions, and final handoff.
- Add recommended-bed plus inpatient confirmation, admission handoff, and later inpatient lifecycle as a separate slice.

Acceptance: outpatient and admission branches are browser-tested independently and cannot produce contradictory active states.

### Phase G — bright hospital UI and localization

- Make the default theme bright with clear white/light surfaces and a restrained medical blue/teal palette.
- Use at least 18 px body text for patient-facing screens, clear 24–36 px headings, 44–48 px controls, strong focus states, and high contrast.
- Create role dashboards around the next required action instead of generic cards.
- Translate every status, priority, task, validation error, and empty state. No raw enum appears in Vietnamese mode.
- Break large role pages into feature components and reusable timeline, queue, patient header, order builder, and medication editor components.

Acceptance: responsive checks at common desktop/tablet/mobile sizes, keyboard navigation, readable zoom at 200%, and no mojibake/raw workflow codes.

### Phase H — end-to-end verification

Automate at least these browser scenarios:

1. Returning patient → reception → consultation → no tests → treatment → payment → pharmacy → complete.
2. New patient/account → password change → consultation → lab and imaging → real chest AI where compatible → reconsultation → complete.
3. Severe case → admission request → staff-confirmed bed assignment.
4. AI/Hermes/CDS unavailable → manual clinical workflow still completes.
5. Cross-patient access, wrong-role actions, duplicate queue calls, unavailable bed, and invalid transitions are denied.

Every phase runs pytest, Ruff, mypy, frontend typecheck/build, relevant browser tests, migrations on a fresh database, and upgrade from the current database.

## 5. Non-negotiable safety rules

- Never use medical identifiers as passwords or expose them in URLs/logs.
- Do not fake CCCD/BHYT lookup; use an authorized adapter or label manual verification.
- Do not call a raw AI score a clinical probability without validation evidence.
- AI/CDS suggestions, doctor diagnosis, and doctor treatment remain separate records.
- Do not implement AI or Hermes model internals in the Web repository.
- Never auto-assign an occupied or unconfirmed bed.
- Preserve existing DICOM, AI, review, report, auth, audit, and legacy Study functionality.

## 6. Execution status — 2026-09-26

Phases A–G have substantial implementation in the current working tree: queue correctness, reception wizard/identity, patient guidance/public display, CDS boundary, lab attachments, multiple medications, admission transfer/discharge, and bright visual styling. Automated backend and build checks pass. Phase H remains partial because the new cross-role Hospital V2 browser scenarios are not yet automated. See `HOSPITAL-WORKFLOW-V2-TEST-REPORT.md` and `ACTUAL-WEB-STATUS.md` for exact evidence and remaining work.