# ADR-0009 — Cách ly Hermes live demo khỏi luồng lâm sàng

**Status:** Accepted for local school demo only.

The existing doctor Study page needs a visible Hermes Plus demonstration using the generated E2 study. The clinical Hermes route and Case V2 EvidenceSet cannot accept this synthetic demonstration as a trusted assessment.

The backend exposes a separate development-only endpoint, pinned to one generated study ID, and sends only the 14 numeric E2 decisions to a Mac loopback Hermes service. The Hermes service owns the saved SIWC session and runs the existing guarded pinned Agent. The browser and backend never receive OAuth credentials. The returned result remains ephemeral in the doctor's browser and is marked nonclinical. A channel token protects the host bridge; the clinical route, worker, database assessment and provider gates remain unchanged.

This adds no framework or database migration. The opt-in Compose override is never part of the default deployment. A future production Case integration requires its own immutable evidence and provider/data approvals; this demo endpoint is not that integration.
