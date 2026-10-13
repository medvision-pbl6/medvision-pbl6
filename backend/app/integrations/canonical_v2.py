"""Strict ClinicalCase V2 data contract. This module is not wired to legacy workers."""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .canonical_v1 import (
    CANONICAL_CLASSES,
    AIFindingV1,
    AIInput,
    AIModelMetadata,
    DraftReportV1,
    HermesAssessmentV1,
    HermesMetadataV1,
    NoFindingPolicyV1,
)
from .case_canonical import content_sha256

HEX_SHA256 = r"^[0-9a-f]{64}$"
Availability = Literal["PRESENT", "MISSING", "UNKNOWN"]
Source = Literal["RECORD", "USER_PROVIDED", "CLINICIAN", "STAFF_TRANSCRIPTION", "PATIENT_REPORTED", "LAB", "VITAL_SIGN", "IMAGE_MODEL"]
CaseStatus = Literal["DRAFT", "COLLECTING", "EVIDENCE_READY", "REASONING_PENDING", "NEED_MORE_DATA", "REASONING_FAILED", "REVIEW_READY", "REVIEWING", "REVIEWED", "SIGNED", "RELEASED", "CLOSED"]


class StrictV2(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)

    @model_validator(mode="after")
    def timezone_required(self) -> StrictV2:
        for value in self.__dict__.values():
            if isinstance(value, datetime) and (value.tzinfo is None or value.utcoffset() is None):
                raise ValueError("timestamps must include timezone")
        return self


class CaseIdentityV2(StrictV2):
    schema_version: Literal["2.0"]
    patient_id: UUID
    case_id: UUID
    status: CaseStatus
    version: int = Field(ge=1)


class ClinicalSectionV1(StrictV2):
    availability: Availability
    provided: bool
    verified: bool
    source: Source
    record_refs: list[UUID]
    observed_at: datetime | None
    value: Any

    @model_validator(mode="after")
    def valid_missingness(self) -> ClinicalSectionV1:
        if self.availability != "PRESENT" and (self.provided or self.verified or self.value is not None):
            raise ValueError("missing/unknown section must have null value and false provided/verified")
        if self.availability == "PRESENT" and (not self.provided or self.value is None):
            raise ValueError("present section requires provided value")
        if self.verified and not self.provided:
            raise ValueError("verified implies provided")
        return self


class ClinicalSectionsV1(StrictV2):
    demographics: ClinicalSectionV1
    clinician_request: ClinicalSectionV1
    symptoms: ClinicalSectionV1
    history: ClinicalSectionV1
    risk_factors: ClinicalSectionV1
    vitals: ClinicalSectionV1
    laboratory: ClinicalSectionV1


class StudyRefV1(StrictV2):
    study_id: UUID
    role: Literal["CURRENT"]


class ImageRefV1(StrictV2):
    study_id: UUID
    image_id: UUID
    evidence_sha256: str = Field(pattern=HEX_SHA256)


class AIResultRefV1(StrictV2):
    study_id: UUID
    ai_result_id: UUID
    image_id: UUID
    evidence_sha256: str = Field(pattern=HEX_SHA256)


class PriorStudyRefV1(StrictV2):
    study_id: UUID
    role: Literal["PRIOR_EVIDENCE"]
    selection_reason: str = Field(min_length=1)
    provenance: Source
    evidence_sha256: str = Field(pattern=HEX_SHA256)


class RecordRefV1(StrictV2):
    record_id: UUID
    study_id: UUID
    evidence_sha256: str = Field(pattern=HEX_SHA256)


class ClinicalSnapshotV1(StrictV2):
    clinical_snapshot_id: UUID
    snapshot_schema_version: Literal["1.0"]
    case_id: UUID
    patient_id: UUID
    version: int = Field(ge=1)
    created_at: datetime
    created_by: UUID
    clinical_question: str = Field(min_length=1)
    question_source: Literal["CLINICIAN", "STAFF_TRANSCRIPTION", "PATIENT_REPORTED"]
    workflow_mode: Literal["WITH_LABS", "MISSING_LABS"]
    sections: ClinicalSectionsV1
    study_refs: list[StudyRefV1] = Field(min_length=1)
    image_refs: list[ImageRefV1] = Field(min_length=1)
    ai_result_refs: list[AIResultRefV1] = Field(min_length=1)
    canonical_ai_results: list[AIAnalyzeResultV2] = Field(min_length=1)
    prior_study_refs: list[PriorStudyRefV1]
    laboratory_refs: list[RecordRefV1]
    document_refs: list[RecordRefV1]
    missing_tests: list[str]
    content_sha256: str = Field(pattern=HEX_SHA256)

    @model_validator(mode="after")
    def digest_and_scope(self) -> ClinicalSnapshotV1:
        if content_sha256(self.model_dump(mode="json")) != self.content_sha256:
            raise ValueError("SNAPSHOT_DIGEST_MISMATCH")
        if {item.ai_result_id for item in self.canonical_ai_results} != {item.ai_result_id for item in self.ai_result_refs}:
            raise ValueError("canonical AI result references disagree")
        if any(item.case_id != self.case_id or item.patient_id != self.patient_id for item in self.canonical_ai_results):
            raise ValueError("canonical AI result scope disagrees with snapshot")
        by_result = {item.ai_result_id: item for item in self.canonical_ai_results}
        if any(
            by_result[ref.ai_result_id].study_id != ref.study_id
            or by_result[ref.ai_result_id].image_id != ref.image_id
            or content_sha256(by_result[ref.ai_result_id].model_dump(mode="json"), exclude_own_digest=False) != ref.evidence_sha256
            for ref in self.ai_result_refs
        ):
            raise ValueError("canonical AI evidence digest or scope disagrees with reference")
        study_ids = {ref.study_id for ref in self.study_refs}
        if not study_ids or {ref.study_id for ref in self.image_refs} != study_ids or {ref.study_id for ref in self.ai_result_refs} != study_ids:
            raise ValueError("every selected Study needs image and AI evidence")
        if any(ref.image_id not in {image.image_id for image in self.image_refs if image.study_id == ref.study_id}
               for ref in self.ai_result_refs):
            raise ValueError("AI result image is outside selected images")
        if self.workflow_mode == "WITH_LABS" and self.sections.laboratory.availability != "PRESENT":
            raise ValueError("WITH_LABS requires present laboratory data")
        return self


class EvidenceSetV1(StrictV2):
    evidence_set_id: UUID
    case_id: UUID
    patient_id: UUID
    revision: int = Field(ge=1)
    parent_evidence_set_id: UUID | None
    clinical_snapshot_id: UUID
    clinical_snapshot_version: int = Field(ge=1)
    clinical_snapshot_digest: str = Field(pattern=HEX_SHA256)
    study_refs: list[StudyRefV1] = Field(min_length=1)
    ai_result_refs: list[AIResultRefV1] = Field(min_length=1)
    image_refs: list[ImageRefV1] = Field(min_length=1)
    prior_study_refs: list[PriorStudyRefV1]
    laboratory_refs: list[RecordRefV1]
    document_refs: list[RecordRefV1]
    created_by: UUID
    created_at: datetime
    revision_reason: str = Field(min_length=1)
    content_sha256: str = Field(pattern=HEX_SHA256)

    @model_validator(mode="after")
    def revision_chain_and_digest(self) -> EvidenceSetV1:
        if (self.revision == 1) != (self.parent_evidence_set_id is None):
            raise ValueError("evidence parent required exactly after revision 1")
        if content_sha256(self.model_dump(mode="json")) != self.content_sha256:
            raise ValueError("evidence digest mismatch")
        studies = {ref.study_id for ref in self.study_refs}
        if {ref.study_id for ref in self.ai_result_refs} != studies or {ref.study_id for ref in self.image_refs} != studies:
            raise ValueError("EvidenceSet Study/image/AI coverage mismatch")
        return self


class AIAnalyzeRequestV2(StrictV2):
    schema_version: Literal["2.0"]
    patient_id: UUID
    case_id: UUID
    study_id: UUID
    image_id: UUID
    ai_run_id: UUID
    input: AIInput
    idempotency_key: str = Field(min_length=16, max_length=128)
    correlation_id: UUID


class AIAnalyzeResultV2(StrictV2):
    schema_version: Literal["2.0"]
    patient_id: UUID
    case_id: UUID
    study_id: UUID
    image_id: UUID
    ai_run_id: UUID
    ai_result_id: UUID
    status: Literal["COMPLETED"]
    model: AIModelMetadata
    findings: list[AIFindingV1] = Field(min_length=14, max_length=14)
    no_finding_policy: NoFindingPolicyV1
    is_mock: bool

    @model_validator(mode="after")
    def canonical_findings(self) -> AIAnalyzeResultV2:
        if tuple(item.class_id for item in self.findings) != tuple(range(14)) or tuple(item.name for item in self.findings) != CANONICAL_CLASSES:
            raise ValueError("14 canonical classes in order required")
        return self


class AIServiceInputV2(StrictV2):
    image_ref: str = Field(min_length=1)
    input_sha256: str = Field(pattern=HEX_SHA256)
    input_mode: Literal["RAW_DICOM", "CACHE_IMAGE", "EXTERNAL_IMAGE"]
    media_type: Literal["application/dicom", "image/png", "image/jpeg"]

    @model_validator(mode="after")
    def explicit_mode_media_pair(self) -> AIServiceInputV2:
        if self.input_mode == "RAW_DICOM" and self.media_type != "application/dicom":
            raise ValueError("RAW_DICOM requires application/dicom")
        if self.input_mode != "RAW_DICOM" and self.media_type not in {"image/png", "image/jpeg"}:
            raise ValueError("cached/external input requires PNG or JPEG")
        return self


class AIAnalyzeServiceRequestV2(StrictV2):
    """Authenticated Case V2 wire request; separate from frozen V1 and snapshot contracts."""
    schema_version: Literal["2.0"]
    patient_id: UUID = Field(strict=False)
    case_id: UUID = Field(strict=False)
    study_id: UUID = Field(strict=False)
    image_id: UUID = Field(strict=False)
    ai_run_id: UUID = Field(strict=False)
    ai_result_id: UUID = Field(strict=False)
    idempotency_key: str = Field(min_length=16, max_length=128)
    correlation_id: UUID = Field(strict=False)
    input: AIServiceInputV2

    @model_validator(mode="after")
    def reference_matches_image(self) -> AIAnalyzeServiceRequestV2:
        if self.input.image_ref != f"image://{self.image_id}":
            raise ValueError("IMAGE_REFERENCE_INVALID")
        return self


class AIAnalyzeServiceResponseV2(AIAnalyzeResultV2):
    """Wire provenance fields kept outside the immutable canonical AI result payload."""
    correlation_id: UUID
    input_sha256: str = Field(pattern=HEX_SHA256)
    provenance: Literal["IMAGE_MODEL"]
    completed_at: datetime


class CurrentStudyV2(StrictV2):
    study_id: UUID
    image_ids: list[UUID] = Field(min_length=1)
    ai_result_ids: list[UUID] = Field(min_length=1)


class HermesAnalyzeRequestV2(StrictV2):
    schema_version: Literal["2.0"]
    patient_id: UUID
    case_id: UUID
    clinical_snapshot_id: UUID
    clinical_snapshot_digest: str = Field(pattern=HEX_SHA256)
    evidence_set_id: UUID
    evidence_set_revision: int = Field(ge=1)
    evidence_set_digest: str = Field(pattern=HEX_SHA256)
    current_studies: list[CurrentStudyV2] = Field(min_length=1)
    selected_prior_studies: list[PriorStudyRefV1]
    clinical_snapshot: ClinicalSnapshotV1
    hermes_run_id: UUID
    idempotency_key: str = Field(min_length=16, max_length=128)
    correlation_id: UUID

    @model_validator(mode="after")
    def matching_snapshot(self) -> HermesAnalyzeRequestV2:
        s = self.clinical_snapshot
        if (self.case_id, self.patient_id, self.clinical_snapshot_id, self.clinical_snapshot_digest) != (s.case_id, s.patient_id, s.clinical_snapshot_id, s.content_sha256):
            raise ValueError("Hermes snapshot identity mismatch")
        return self


class HermesAnalyzeResponseV2(StrictV2):
    schema_version: Literal["2.0"]
    patient_id: UUID
    case_id: UUID
    clinical_snapshot_id: UUID
    evidence_set_id: UUID
    hermes_run_id: UUID
    request_sha256: str = Field(pattern=HEX_SHA256)
    status: Literal["COMPLETED"]
    hermes: HermesMetadataV1
    assessment: HermesAssessmentV1
    draft_report: DraftReportV1
    finalized: Literal[False]
    is_mock: Literal[False]

    @model_validator(mode="after")
    def verified_live_metadata(self) -> HermesAnalyzeResponseV2:
        if not self.hermes.provider or not self.hermes.model or self.hermes.provider.lower() == "mock":
            raise ValueError("live Hermes result requires approved provider/model")
        return self


class HermesTestMockResponseV2(StrictV2):
    """Explicit development/test ingestion shape; never accepted as live provenance."""
    schema_version: Literal["2.0"]
    patient_id: UUID
    case_id: UUID
    clinical_snapshot_id: UUID
    evidence_set_id: UUID
    hermes_run_id: UUID
    request_sha256: str = Field(pattern=HEX_SHA256)
    status: Literal["COMPLETED"]
    hermes: HermesMetadataV1
    assessment: HermesAssessmentV1
    draft_report: DraftReportV1
    finalized: Literal[False]
    is_mock: Literal[True]


class ReviewItemV1(StrictV2):
    original_finding_id: UUID | None
    action: Literal["ACCEPT", "EDIT", "REJECT", "ADD", "DEFER"]
    decision_text: str | None
    reason: str
    sequence_index: int = Field(ge=0)


class DoctorReviewV1(StrictV2):
    doctor_review_id: UUID
    case_id: UUID
    evidence_set_id: UUID
    hermes_run_id: UUID | None
    doctor_id: UUID
    expected_case_version: int = Field(ge=1)
    revision: int = Field(ge=1)
    status: Literal["REVIEWING", "REVIEWED", "ABANDONED"]
    fallback_type: Literal["INDEPENDENT_DOCTOR_REVIEW_FALLBACK"] | None
    started_at: datetime
    completed_at: datetime | None
    items: list[ReviewItemV1]
    missing_data_acknowledgments: list[str]

    @model_validator(mode="after")
    def review_gate(self) -> DoctorReviewV1:
        if self.hermes_run_id is None and self.fallback_type != "INDEPENDENT_DOCTOR_REVIEW_FALLBACK":
            raise ValueError("missing Hermes run requires audited fallback")
        if self.status == "REVIEWED" and (self.completed_at is None or any(item.action == "DEFER" for item in self.items)):
            raise ValueError("completed review cannot have DEFER")
        return self


class CaseReportVersionV1(StrictV2):
    report_version_id: UUID
    case_id: UUID
    doctor_review_id: UUID
    evidence_set_id: UUID
    clinical_snapshot_id: UUID
    hermes_run_id: UUID | None
    author_id: UUID
    number: int = Field(ge=1)
    content: str = Field(min_length=1)
    amendment_reason: str | None
    created_at: datetime
    scope: Literal["CASE_REPORT"]


ERROR_HTTP_STATUS = {
    "PATIENT_MISMATCH": 422, "CASE_STUDY_MISMATCH": 422, "PRIOR_PATIENT_MISMATCH": 422,
    "EVIDENCE_SET_STALE": 409, "SNAPSHOT_DIGEST_MISMATCH": 422,
    "REVIEW_EVIDENCE_MISMATCH": 409, "IDEMPOTENCY_CONFLICT": 409,
    "STRUCTURED_OUTPUT_INVALID": 502, "CASE_VERSION_CONFLICT": 409,
    "REPORT_VERSION_CONFLICT": 409, "CASE_CLOSED": 409, "ASSIGNMENT_CONFLICT": 403,
    "MISSING_DATA_UNACKNOWLEDGED": 422, "REVIEW_DEFER_UNRESOLVED": 422,
}


class CanonicalErrorV2(StrictV2):
    code: Literal[
        "PATIENT_MISMATCH", "CASE_STUDY_MISMATCH", "PRIOR_PATIENT_MISMATCH",
        "EVIDENCE_SET_STALE", "SNAPSHOT_DIGEST_MISMATCH", "REVIEW_EVIDENCE_MISMATCH",
        "IDEMPOTENCY_CONFLICT", "STRUCTURED_OUTPUT_INVALID", "CASE_VERSION_CONFLICT",
        "REPORT_VERSION_CONFLICT", "CASE_CLOSED", "ASSIGNMENT_CONFLICT",
        "MISSING_DATA_UNACKNOWLEDGED", "REVIEW_DEFER_UNRESOLVED",
    ]
    message: str
    retryable: Literal[False]


class ErrorEnvelopeV2(StrictV2):
    error: CanonicalErrorV2
    request_id: UUID


class StudyLinkV2(StrictV2):
    study_id: UUID
    case_id: UUID | None
    patient_id: UUID


class ContractRelationshipError(ValueError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def validate_fixture_relationships(graph: dict[str, Any]) -> None:
    """Cross-ID oracle for fixtures; runtime services recheck against locked DB rows."""
    case = CaseIdentityV2.model_validate_json(json.dumps(graph["case"]))
    studies = {s.study_id: s for s in (StudyLinkV2.model_validate_json(json.dumps(item)) for item in graph["studies"])}
    snapshot = ClinicalSnapshotV1.model_validate_json(json.dumps(graph["snapshot"]))
    evidence = EvidenceSetV1.model_validate_json(json.dumps(graph["evidence_set"]))
    if snapshot.case_id != case.case_id or evidence.case_id != case.case_id or snapshot.patient_id != case.patient_id or evidence.patient_id != case.patient_id:
        raise ContractRelationshipError("PATIENT_MISMATCH")
    if snapshot.clinical_snapshot_id != evidence.clinical_snapshot_id or snapshot.content_sha256 != evidence.clinical_snapshot_digest:
        raise ContractRelationshipError("SNAPSHOT_DIGEST_MISMATCH")
    member_ids = {r.study_id for r in evidence.study_refs}
    if not member_ids:
        raise ContractRelationshipError("CASE_STUDY_MISMATCH")
    for study_id in member_ids:
        row = studies.get(study_id)
        if row is None or row.patient_id != case.patient_id:
            raise ContractRelationshipError("PATIENT_MISMATCH")
        if row.case_id != case.case_id:
            raise ContractRelationshipError("CASE_STUDY_MISMATCH")
    for prior in evidence.prior_study_refs:
        row = studies.get(prior.study_id)
        if row is None or row.patient_id != case.patient_id:
            raise ContractRelationshipError("PRIOR_PATIENT_MISMATCH")
        if prior.study_id in member_ids:
            raise ContractRelationshipError("CASE_STUDY_MISMATCH")
    outputs = {item.ai_result_id: item for item in (AIAnalyzeResultV2.model_validate_json(json.dumps(item)) for item in graph["ai_results"])}
    for ref in evidence.ai_result_refs:
        result = outputs.get(ref.ai_result_id)
        if result is None or result.study_id != ref.study_id or result.image_id != ref.image_id or ref.study_id not in member_ids:
            raise ContractRelationshipError("CASE_STUDY_MISMATCH")
    if {r.study_id for r in snapshot.study_refs} != member_ids or evidence.clinical_snapshot_version != snapshot.version:
        raise ContractRelationshipError("REVIEW_EVIDENCE_MISMATCH")
    request = HermesAnalyzeRequestV2.model_validate_json(json.dumps(graph["hermes_request"]))
    if request.case_id != case.case_id or request.patient_id != case.patient_id or request.evidence_set_id != evidence.evidence_set_id or request.evidence_set_revision != evidence.revision or request.evidence_set_digest != evidence.content_sha256:
        raise ContractRelationshipError("REVIEW_EVIDENCE_MISMATCH")
    if {r.study_id for r in request.current_studies} != member_ids:
        raise ContractRelationshipError("CASE_STUDY_MISMATCH")
    review = DoctorReviewV1.model_validate_json(json.dumps(graph["doctor_review"]))
    report = CaseReportVersionV1.model_validate_json(json.dumps(graph["report_version"]))
    if review.case_id != case.case_id or report.case_id != case.case_id or review.evidence_set_id != evidence.evidence_set_id or report.evidence_set_id != evidence.evidence_set_id or report.clinical_snapshot_id != snapshot.clinical_snapshot_id or report.doctor_review_id != review.doctor_review_id or report.hermes_run_id != review.hermes_run_id:
        raise ContractRelationshipError("REVIEW_EVIDENCE_MISMATCH")
