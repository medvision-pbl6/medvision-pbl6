# Relational ERD

```mermaid
erDiagram
User ||--o{ UserRole : has
Role ||--o{ UserRole : assigned
Role ||--o{ RolePermission : grants
Permission ||--o{ RolePermission : included
User ||--o{ AuthSession : opens
User o|--o| Patient : portal
Patient ||--o{ MedicalHistory : has
Patient ||--o{ Medication : takes
Patient ||--o{ Study : owns
Study ||--o{ StudyEvent : transitions
Study ||--o| ClinicalInformation : context
Study ||--o{ Symptom : describes
Study ||--o{ ClinicalDocument : attaches
Study ||--o{ LaboratoryResult : records
Study ||--o| ImagingStudy : images
ImagingStudy ||--o{ ImagingSeries : contains
ImagingSeries ||--o{ ImagingInstance : contains
ImagingInstance ||--o{ ImagingArtifact : derives
Study ||--o{ AIJob : queues
AIJob ||--o{ AIRun : attempts
AIRun ||--o| AIResult : produces
ModelVersion ||--o{ AIResult : provenance
ThresholdVersion ||--o{ AIResult : thresholds
AIResult ||--o{ AIFinding : contains
AIFinding ||--o{ AILocalization : localizes
Study ||--o{ HermesRun : requests
HermesRun ||--o| HermesAssessment : produces
HermesAssessment ||--o{ HermesEvidence : supports
HermesEvidence ||--o{ HermesCitation : cites
HermesAssessment ||--o{ MissingDataRequest : requests
Study ||--o{ DoctorReview : reviews
DoctorReview ||--o{ DoctorReviewItem : decisions
AIFinding o|--o{ DoctorReviewItem : original
DoctorReview ||--o{ DoctorAnnotation : annotates
Study ||--o| Report : reports
Report ||--o{ ReportVersion : versions
Study o|--o{ AuditLog : traced
```
