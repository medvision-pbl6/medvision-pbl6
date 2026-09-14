# Domain model — MVP design

Study is the aggregate root for the diagnostic workflow. This document is the implementation design for Milestone A; completion is tracked in ../MVP-CHECKLIST.md.

All entities have UUID primary keys and UTC timestamps. Foreign keys restrict deletion; user/patient accounts are deactivated. Relationships and repeated clinical facts use relational rows. JSONB is limited to adapter metadata and geometry, never a replacement for findings/reviews/reports.

| Module | Entities | Ownership/invariants |
|---|---|---|
| auth | User, Role, Permission, UserRole, RolePermission, AuthSession | unique normalized email; password hash; refresh digest and revocable sessions |
| patients | Patient, MedicalHistory, Medication | unique patient code, optional unique portal user, staff-managed |
| studies | Study, StudyEvent | patient, creator, assigned doctor, priority, state, optimistic version; append-only events |
| clinical | ClinicalInformation, Symptom | study clinical context and individual symptoms |
| laboratory | ClinicalDocument, LaboratoryResult | study/document provenance, normalized measurements |
| imaging | ImagingStudy, ImagingSeries, ImagingInstance, ImagingArtifact | study/series/SOP UIDs; checksum, size, storage key; no binary DB data |
| ai_results | AIJob, AIRun, AIResult, AIFinding, AILocalization, ModelVersion, ThresholdVersion | job/run attempt, immutable outputs, probabilities 0..1, explicit provenance |
| hermes | HermesRun, HermesAssessment, HermesEvidence, HermesCitation, MissingDataRequest | immutable assessment/draft and cited evidence; missing-data request lifecycle |
| doctor_review | DoctorReview, DoctorReviewItem, DoctorAnnotation | ACCEPT/EDIT/REJECT reference original same-study finding; ADD has no original; correction/reason/actor retained |
| reports | Report, ReportVersion | ordered versions; sign locks content, release exposes only signed released versions |
| audit | AuditLog | append-only actor/action/resource/study/request IDs; no clinical payload or secrets |

Concurrency: study row locks centralize transitions; report version updates use expected version/revision. Immutable tables get PostgreSQL guards as well as API boundaries. Signed report amendment creates a new version; old signed content is never mutated. Patients see only their own studies and released reports, never raw AI/Hermes/internal notes.

Authentication uses short-lived JWT access tokens and opaque refresh cookies with rotation, hashed storage, expiry and session revocation. RolePermission authorizes backend operations; ownership checks remain separate from role permission checks.
