# Hospital workflow gap analysis

## Scope

This audit compares the verified diagnostic-study MVP with the target Vietnamese hospital patient-flow platform. Existing authentication, audit, DICOM viewer, immutable AI outputs, doctor image review, reports and the external DenseNet121 chest X-ray service remain valuable and are retained.

| Area | Current implementation | Target implementation | Gap / migration approach |
|---|---|---|---|
| Aggregate root | `Study` represents most of the visit | `Encounter` represents a visit; Study is imaging under an order | Add Encounter and link new Studies through DiagnosticOrderItem; keep legacy Studies valid |
| Patient registration | Name, DOB, sex, phone, address; optional portal link | CCCD, insurance, emergency contact, search across identifiers, safe account provisioning | Extend Patient, add InsurancePolicy and one-time temporary credential flow |
| Reception | Staff creates patient and Study | Reception creates Encounter, completes intake and routes to a room | Add receptionist permissions, intake API and reception pages |
| Hospital structure | None | Department, Floor, Room, Bed and service catalogs | Add normalized admin-managed catalogs |
| Queue | None | Priority-aware room queues with call/start/complete/transfer | Add QueueTicket with server-side transitions and non-PHI public counters |
| Patient guidance | Study/report lists | Prominent next step, location, ticket and current number | Add patient `/today` projection and stored notifications; use safe polling first |
| Consultation | Clinical data hangs from Study | Encounter notes, symptoms, examination, vitals, organ/system and reconsultation | Add encounter consultation fields/events; retain Study clinical data for compatibility |
| Diagnostic orders | Labs and DICOM entered directly under Study | Doctor order with LAB/IMAGING/FUNCTIONAL_TEST/OTHER items and routed queues | Add catalogs, orders/items and result lifecycle; imaging item may create/link Study |
| Lab | Free-form Study result | Assigned lab queue, structured result, verification and timestamps | Add DiagnosticResult and lab workflow; do not invent ranges |
| Imaging | DICOM and AI are functional | Imaging order → Study → DICOM → real chest AI | Link Study to order/Encounter and admit AI only for supported PA/AP DX/CR chest DICOM |
| AI/Hermes | Real DenseNet121 chest AI, mock Hermes | Scoped decision support; AI never final diagnosis | Preserve immutable AI result; label Hermes mock; final Diagnosis is doctor-owned |
| Review/report | Image-centric doctor review and report | Reconsultation combines all results, diagnosis and care plan | Reuse image review and released report while adding encounter diagnosis/prescription |
| Prescription/care | Patient medication history only | Versioned encounter prescription items and approved instructions | Add Prescription, PrescriptionItem and CareInstruction |
| Billing/pharmacy | None | Invoice/payment followed by pharmacy queue and dispensing | Add normalized invoice/items, payment status and dispense confirmation |
| Admission | None | Admission request, ward/room/bed assignment | Add Admission and Bed; never auto-assign unavailable beds |
| Notifications | None | Stored queue/room/result/payment/pharmacy/admission events | Add Notification with patient ownership and read status |
| RBAC | PATIENT, STAFF, DOCTOR, ADMIN | Nine logical roles with fine-grained permissions | Preserve STAFF compatibility; seed additional roles and least-privilege grants |
| Localization/UI | VI/EN exists; several raw codes/literals remain | Vietnamese default, complete labels, bright hospital UI and accessible controls | Centralize workflow/status/error translation and introduce role-specific pages incrementally |
| Audit | Auth, Study, AI, review and report events | All encounter/queue/order/payment/dispense/admission actions | Reuse append-only AuditLog and add encounter event history |

## Compatibility rules

- Existing Studies remain readable and their state machine is unchanged.
- New imaging Studies may reference an Encounter and DiagnosticOrderItem; these links are nullable for legacy rows.
- AI Result and Doctor Review stay separate and immutable.
- DenseNet121 is invoked only for supported chest radiographs. Missing PA/AP metadata produces a clear compatibility error and never fabricates a view.
- Hermes remains visibly marked `DEVELOPMENT MOCK` until a real authorized service is configured.
- Existing STAFF accounts remain usable while new operational roles are introduced.

## Implementation slices

1. Core hospital structure, Encounter state machine, queue and patient next-step projection.
2. Reception registration/routing and safe patient account provisioning.
3. Consultation, diagnostic orders, lab/imaging routing and return-to-doctor loop.
4. Doctor diagnosis, prescription and care instructions.
5. Billing, pharmacy, admission and notifications.
6. Role-specific UI, accessibility, E2E verification and documentation refresh.

## Implementation result

The six implementation slices above are now represented in migrations 0006 and 0007, backend APIs, role workspaces and integration tests. Safe polling is the intentional first transport for patient guidance. Government insurance, a real Hermes service and clinical validation remain external integrations and are not represented as complete. The current frontend provides functional role screens; further visual refinement can continue without changing the new domain boundaries.