# Role permissions v2

Permissions enforce actions; routes and navigation reflect the logical role but do not replace backend authorization.

| Role | Main permissions |
|---|---|
| RECEPTIONIST | patient read/write, encounter read/write, queue read/write |
| PATIENT | own encounters, own notifications, own studies and released reports |
| DOCTOR | encounters, consultations, diagnostic orders/results read, room queues, imaging review and reports |
| LAB_STAFF | diagnostic order queue, result verification, queues |
| IMAGING_STAFF | imaging order queue, DICOM/Study read/write, pre-scan clinical notes, AI job request, queues |
| CASHIER | billing read/write, encounter read (redacted non-clinical), and billing-room queue service (`queues.write`) |
| PHARMACIST | pharmacy read/write and encounter read (prescription-scoped) |
| INPATIENT_STAFF | admission read/write, patient and encounter read |
| ADMIN | hospital catalogs, staff assignments, public content, AI job monitoring, audit, and user/RBAC administration (`admin.manage`, `hospital.admin`, `audit.read` — strictly isolated from clinical/financial writes) |
| STAFF | read-only patient guidance and lobby support (`patients.read`, `encounters.read`, `queues.read` — masked PII/non-clinical) |

Patient-owned endpoints resolve the authenticated user's Patient record and return 404 for another patient's encounter. Raw AI/Hermes internals, doctor notes and audit logs are not exposed through patient workflow endpoints.

Development roles/accounts are created explicitly with `python -m app.modules.auth.seed`; migrations never create demo users. New patient portal accounts receive the PATIENT role, a random temporary password returned only in the registration response, and `must_change_password=true`.
