# Real AI with mock Hermes

Current verified configuration is AI_PROVIDER=http and HERMES_PROVIDER=mock. Hermes reasoning remains a DEVELOPMENT MOCK; this task does not implement RAG or Hermes internals.

The worker loads HermesRun.ai_result_id from PostgreSQL, serializes that immutable AIResult with its provenance and findings, and adds clinical information, symptoms, laboratory values and study ID. It does not call the mock AI adapter to construct Hermes input. Tests capture the adapter payload and compare the result ID/provenance with the persisted AI row; live E2E also checks the HermesRun reference.

HermesAssessment, DoctorReview and signed ReportVersion remain separate records. Hermes cannot rewrite AIResult. Doctor UI shows REAL AI for model inference and a separate DEVELOPMENT MOCK warning for Hermes. Patients receive only the approved, released report.

The existing HTTP Hermes adapter remains available for a future, separately authorized integration. No claim of medical reasoning equivalence or real Hermes readiness is made. Wire contract: POST /v1/assess; see 09-INTEGRATION-CONTRACTS.md.
