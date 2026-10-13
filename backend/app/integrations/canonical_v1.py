"""Phase-1 wire contracts. These are not yet connected to the MVP workers."""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

SCHEMA_VERSION = "1.0"
HERMES_VERSION = "0.21.4"
HERMES_COMMIT = "2552fb543bd12a326d23449f41a9c13c48eb4e9a"
CANONICAL_CLASSES = (
    "Aortic enlargement", "Atelectasis", "Calcification", "Cardiomegaly",
    "Consolidation", "ILD", "Infiltration", "Lung Opacity", "Nodule/Mass",
    "Other lesion", "Pleural effusion", "Pleural thickening",
    "Pneumothorax", "Pulmonary fibrosis",
)
HEX_SHA256 = r"^[0-9a-f]{64}$"


class StrictContract(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class InternalError(StrictContract):
    code: str
    message: str
    retryable: bool


class ErrorEnvelope(StrictContract):
    error: InternalError
    request_id: UUID


class AIInput(StrictContract):
    kind: Literal["DICOM", "PNG", "JPEG"]
    input_mode: Literal["RAW_DICOM", "CACHE_IMAGE", "EXTERNAL_IMAGE"]
    content_ref: str = Field(min_length=1)
    sha256: str = Field(pattern=HEX_SHA256)


class AIAnalyzeRequest(StrictContract):
    schema_version: Literal["1.0"]
    case_id: UUID
    study_id: UUID
    image_id: UUID
    ai_run_id: UUID
    input: AIInput
    idempotency_key: str = Field(min_length=16, max_length=128)
    correlation_id: UUID

    @model_validator(mode="after")
    def case_is_study(self) -> AIAnalyzeRequest:
        if self.case_id != self.study_id:
            raise ValueError("Phase-1 case_id must equal study_id")
        return self


class AIModelMetadata(StrictContract):
    name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    weights_sha256: str = Field(pattern=HEX_SHA256)
    preprocessing_version: str = Field(min_length=1)
    threshold_version: str = Field(min_length=1)
    score_calibrated_as_probability: Literal[False]


class UnverifiedVisualization(StrictContract):
    kind: Literal["UNVERIFIED_VISUALIZATION"]
    artifact_ref: str = Field(min_length=1)
    method: Literal["GRAD_CAM", "PSEUDO_BOX"]
    verified: Literal[False]


class AIFindingV1(StrictContract):
    class_id: int = Field(ge=0, le=13)
    name: str
    score: float = Field(ge=0, le=1)
    threshold: float = Field(ge=0, le=1)
    margin: float = Field(ge=-1, le=1)
    decision: Literal["POSITIVE", "NEGATIVE"]
    confidence_band: Literal[
        "NEAR_THRESHOLD_POSITIVE", "CLEAR_POSITIVE",
        "NEAR_THRESHOLD_NEGATIVE", "CLEAR_NEGATIVE",
    ]
    source: Literal["IMAGE_MODEL"]
    provided: Literal[True]
    verified: Literal[False]
    visualizations: list[UnverifiedVisualization] = Field(default_factory=list)

    @model_validator(mode="after")
    def preserve_model_semantics(self) -> AIFindingV1:
        if self.name != CANONICAL_CLASSES[self.class_id]:
            raise ValueError("class name does not match canonical class_id")
        if abs(self.margin - (self.score - self.threshold)) > 1e-8:
            raise ValueError("margin must equal score minus threshold")
        positive = self.score >= self.threshold
        expected_decision = "POSITIVE" if positive else "NEGATIVE"
        near = abs(self.margin) <= 0.05
        expected_band = ("NEAR_THRESHOLD_" if near else "CLEAR_") + expected_decision
        if self.decision != expected_decision or self.confidence_band != expected_band:
            raise ValueError("decision/confidence_band disagree with model score")
        return self


class NoFindingPolicyV1(StrictContract):
    state: Literal[
        "NO_FINDING_MISSING", "NO_FINDING_CONTRADICTION",
        "NO_FINDING_WITHIN_14_CLASS_TAXONOMY",
        "POSITIVE_FINDING_WITH_NO_FINDING_NEGATIVE", "NO_FINDING_NOT_ESTABLISHED",
    ]
    disease_exclusion_supported: Literal[False]


class AIAnalyzeResponse(StrictContract):
    schema_version: Literal["1.0"]
    case_id: UUID
    study_id: UUID
    image_id: UUID
    ai_run_id: UUID
    status: Literal["COMPLETED"]
    model: AIModelMetadata
    findings: list[AIFindingV1] = Field(min_length=14, max_length=14)
    no_finding_policy: NoFindingPolicyV1
    is_mock: bool

    @model_validator(mode="after")
    def canonical_identity_and_order(self) -> AIAnalyzeResponse:
        if self.case_id != self.study_id:
            raise ValueError("Phase-1 case_id must equal study_id")
        if tuple(item.name for item in self.findings) != CANONICAL_CLASSES:
            raise ValueError("findings must follow the 14-class canonical order")
        if tuple(item.class_id for item in self.findings) != tuple(range(14)):
            raise ValueError("class_id must be unique and in canonical order")
        return self


class ProvenancedSection(StrictContract):
    provided: bool
    verified: bool
    source: Literal["USER_PROVIDED", "VITAL_SIGN", "LAB", "CLINICIAN", "RECORD"]
    availability: Literal["PRESENT", "MISSING", "UNKNOWN"]
    value: Any = None

    @model_validator(mode="after")
    def preserve_missingness(self) -> ProvenancedSection:
        if self.availability != "PRESENT" and (self.provided or self.verified):
            raise ValueError("missing/unknown data cannot be provided or verified")
        if self.availability != "PRESENT" and self.value is not None:
            raise ValueError("missing/unknown data cannot contain a value")
        if self.verified and not self.provided:
            raise ValueError("verified data must first be provided")
        return self


class ClinicalSnapshotV1(StrictContract):
    schema_version: Literal["1.0"]
    workflow_mode: Literal["WITH_LABS", "MISSING_LABS"]
    general_info: ProvenancedSection
    symptoms: ProvenancedSection
    history: ProvenancedSection
    risk_factors: ProvenancedSection
    vitals: ProvenancedSection
    laboratory: ProvenancedSection
    clinician_request: ProvenancedSection
    missing_tests: list[str]


class PriorStudyV1(StrictContract):
    study_id: UUID
    acquired_at: str
    evidence_ref: str
    provenance: str = Field(min_length=1)


class HermesAnalyzeRequest(StrictContract):
    schema_version: Literal["1.0"]
    case_id: UUID
    study_id: UUID
    image_id: UUID
    ai_run_id: UUID
    hermes_run_id: UUID
    ai_result: AIAnalyzeResponse
    clinical_snapshot: ClinicalSnapshotV1
    prior_studies: list[PriorStudyV1]
    idempotency_key: str = Field(min_length=16, max_length=128)
    correlation_id: UUID

    @model_validator(mode="after")
    def consistent_ids(self) -> HermesAnalyzeRequest:
        if self.case_id != self.study_id or any(
            getattr(self, key) != getattr(self.ai_result, key)
            for key in ("case_id", "study_id", "image_id", "ai_run_id")
        ):
            raise ValueError("Hermes request IDs must match canonical AI result")
        return self


class HermesMetadataV1(StrictContract):
    version: Literal["0.21.4"]
    commit: Literal["2552fb543bd12a326d23449f41a9c13c48eb4e9a"]
    provider: str | None
    model: str | None
    skill_set_hash: str = Field(pattern=HEX_SHA256)


class ReasoningEvidenceV1(StrictContract):
    description: str
    source: str = Field(min_length=1)
    availability: Literal["PRESENT", "MISSING", "UNKNOWN"]
    verified: bool
    provenance: str = Field(min_length=1)


class FindingAssessmentV1(StrictContract):
    finding: str
    assessment: str
    evidence: list[ReasoningEvidenceV1]
    provenance: str = Field(min_length=1)


class HypothesisV1(StrictContract):
    name: str
    rationale: str
    uncertainty: str
    provenance: str = Field(min_length=1)


class MissingDataV1(StrictContract):
    field_name: str
    reason: str
    availability: Literal["MISSING", "UNKNOWN"]
    provenance: str = Field(min_length=1)


class ReasoningNoteV1(StrictContract):
    description: str
    provenance: str = Field(min_length=1)


class HermesAssessmentV1(StrictContract):
    finding_assessments: list[FindingAssessmentV1]
    hypotheses: list[HypothesisV1]
    evidence: list[ReasoningEvidenceV1]
    missing_data: list[MissingDataV1]
    conflicts: list[ReasoningNoteV1]
    safety_flags: list[ReasoningNoteV1]
    temporal: ReasoningNoteV1 | None
    arbitration: ReasoningNoteV1 | None
    no_finding_policy: NoFindingPolicyV1
    provenance: str = Field(min_length=1)
    invariant_trace: list[ReasoningNoteV1]

    @model_validator(mode="after")
    def contradiction_has_trace(self) -> HermesAssessmentV1:
        if self.no_finding_policy.state == "NO_FINDING_CONTRADICTION" and not self.conflicts:
            raise ValueError("No Finding contradiction requires an explicit conflict")
        return self


class DraftReportV1(StrictContract):
    content: str
    format: Literal["markdown"]
    review_status: Literal["PENDING_CLINICIAN_REVIEW"]
    requires_doctor_review: Literal[True]


class HermesAnalyzeResponse(StrictContract):
    schema_version: Literal["1.0"]
    case_id: UUID
    study_id: UUID
    image_id: UUID
    ai_run_id: UUID
    hermes_run_id: UUID
    status: Literal["COMPLETED"]
    hermes: HermesMetadataV1
    assessment: HermesAssessmentV1
    draft_report: DraftReportV1
    finalized: Literal[False]
    is_mock: bool

    @model_validator(mode="after")
    def no_business_finalization(self) -> HermesAnalyzeResponse:
        if self.case_id != self.study_id:
            raise ValueError("Phase-1 case_id must equal study_id")
        if not self.is_mock and (self.hermes.provider is None or self.hermes.model is None):
            raise ValueError("live Hermes result requires configured provider and model")
        return self
