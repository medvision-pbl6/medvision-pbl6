# ADR-0011 — Hermes workup handoff vào luồng bệnh viện

**Status:** Implemented as a gated contract; clinical provider release pending.

Hermes can propose additional diagnostic services, but a model output must not create orders or consume results on its own. The previous E2 demo workup is synthetic-only and remains separate.

The Hermes HTTP contract now accepts at most five unique structured `workup_tests` with codes CBC, CRP, SPUTUM_CULTURE, ABG or CHEST_CT. A mock response cannot contain them. A non-mock, encounter-linked assessment may persist a proposal. The doctor chooses a subset, then the backend resolves every selected code to an active `ServiceCatalog` row with the expected LAB/IMAGING category and a valid destination room. The existing hospital order transaction creates `DiagnosticOrder`, items and room tickets. Duplicate approval, stale assessment, mock source, missing catalog or incompatible room fail closed. LAB and IMAGING queues retain their current role and room checks.

Each staff result is confirmed through the existing authenticated `verified_by`/`verified_at` workflow. Once all selected order items have confirmed results, the workup records `RESULTS_VERIFIED_APP` and a durable `BLOCKED_PROVIDER` reassessment intent. This is **application confirmation**, not a PKI signature. No result contents are sent to Hermes by this handoff. No automatic second inference, diagnosis, report signing or release occurs while the clinical provider/data and immutable Case V2 gates are closed.

The code path is exercised only with synthetic records in a disposable test database. `HERMES_CLINICAL_WORKUP_ORDERS_ENABLED` defaults to false, and existing production AIResult handling still rejects non-mock clinical Hermes execution. Operational rollout requires explicit provider/data approval, service catalog configuration and a trusted Case V2 result snapshot before either order creation or the blocked intent can become a Hermes job.
