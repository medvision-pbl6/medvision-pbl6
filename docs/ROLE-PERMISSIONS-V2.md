# Role permissions v2

Permissions enforce actions; routes and navigation reflect the logical role but do not replace backend authorization.

| Role | Main permissions |
|---|---|
| RECEPTIONIST | patient read/write, encounter read/write, queue read/write |
| PATIENT | own encounters, own notifications, own studies and released reports |
| DOCTOR | encounters, consultations, diagnostic orders/results read, room queues, imaging review and reports |
| LAB_STAFF | diagnostic order queue, result verification, queues |
| IMAGING_STAFF | imaging order queue, DICOM/Study read/write, AI job request, queues |
| CASHIER | billing read/write and encounter read |
| PHARMACIST | pharmacy read/write and encounter read |
| INPATIENT_STAFF | admission read/write, patient and encounter read |
| ADMIN | hospital catalogs, assignments, audit, user/RBAC administration and operational read/write |
| STAFF | retained compatibility role for reception and the earlier Study workflow |

Patient-owned endpoints resolve the authenticated user's Patient record and return 404 for another patient's encounter. Raw AI/Hermes internals, doctor notes and audit logs are not exposed through patient workflow endpoints.

Development roles/accounts are created explicitly with `python -m app.modules.auth.seed`; migrations never create demo users. New patient portal accounts receive the PATIENT role, a random temporary password returned only in the registration response, and `must_change_password=true`.
