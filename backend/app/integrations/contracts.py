import math
from typing import Any, Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Localization(Contract):
    instance_id: UUID
    kind: Literal["BOX", "HEATMAP"] = "BOX"
    heatmap_png_base64: str | None = Field(default=None, max_length=1400000)
    map_width: int | None = Field(default=None, ge=1, le=384)
    map_height: int | None = Field(default=None, ge=1, le=384)
    frame: int = Field(default=0, ge=0)
    x: float = Field(ge=0)
    y: float = Field(ge=0)
    width: float = Field(gt=0)
    height: float = Field(gt=0)


class Finding(Contract):
    instance_id: UUID | None = None
    threshold: float | None = Field(default=None, ge=0, le=1)
    positive: bool | None = None
    label: str = Field(min_length=1, max_length=200)
    probability: float = Field(ge=0, le=1)
    description: str = Field(default="", max_length=10000)
    localizations: list[Localization] = Field(default_factory=list, max_length=100)


    @model_validator(mode="after")
    def valid_decision(self) -> "Finding":
        if (self.threshold is None) != (self.positive is None):
            raise ValueError("Threshold and decision must both be present or absent")
        if self.threshold is not None and self.positive != (self.probability >= self.threshold):
            raise ValueError("Decision does not match threshold")
        return self


class AIProvenance(Contract):
    provider: Literal["real"]
    checkpoint_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    ai_repository_commit: str = Field(pattern=r"^[a-f0-9]{40}$")
    service_version: str = Field(min_length=1, max_length=100)
    ordered_labels: list[str] = Field(min_length=1, max_length=1000)
    request_id: str = Field(min_length=1, max_length=100)
    device: str = Field(max_length=50)
    timing_ms: dict[str, float]

    @model_validator(mode="after")
    def valid_metadata(self) -> "AIProvenance":
        if len(self.ordered_labels) != len(set(self.ordered_labels)) or any(not s.strip() for s in self.ordered_labels):
            raise ValueError("Invalid ordered labels")
        if any(not math.isfinite(v) or v < 0 for v in self.timing_ms.values()):
            raise ValueError("Invalid timings")
        return self

class AIResponse(Contract):
    provenance: AIProvenance | None = None
    warnings: list[str] = Field(default_factory=list, max_length=1000)
    model_name: str = Field(min_length=1, max_length=100)
    model_version: str = Field(min_length=1, max_length=100)
    preprocessing_version: str = Field(min_length=1, max_length=100)
    threshold_version: str = Field(min_length=1, max_length=100)
    summary: str = Field(max_length=20000)
    findings: list[Finding] = Field(max_length=1000)
    is_mock: bool = False


class Citation(Contract):
    title: str = Field(min_length=1, max_length=500)
    url: HttpUrl = Field(max_length=1000)


class Evidence(Contract):
    category: Literal["SUPPORTING", "CONTRADICTING", "UNSPECIFIED"] = "UNSPECIFIED"
    description: str = Field(max_length=10000)
    citations: list[Citation] = Field(default_factory=list, max_length=30)


class MissingData(Contract):
    field_name: Literal["chief_complaint", "history", "notes"]
    reason: str = Field(min_length=1, max_length=2000)


class DiagnosticWorkupSuggestion(Contract):
    """A bounded candidate for a doctor's order decision, never an order itself."""

    service_code: Literal["CBC", "CRP", "SPUTUM_CULTURE", "ABG", "CHEST_CT"]
    reason: str = Field(min_length=1, max_length=2000)


class HermesResponse(Contract):
    service_version: str = Field(min_length=1, max_length=100)
    assessment: str = Field(max_length=20000)
    draft_report: str = Field(max_length=30000)
    evidence: list[Evidence] = Field(default_factory=list, max_length=100)
    missing_data: list[MissingData] = Field(default_factory=list, max_length=30)
    workup_tests: list[DiagnosticWorkupSuggestion] = Field(default_factory=list, max_length=5)
    is_mock: bool = False

    @model_validator(mode="after")
    def unique_workup_tests(self) -> "HermesResponse":
        codes = [item.service_code for item in self.workup_tests]
        if len(codes) != len(set(codes)) or (self.is_mock and codes):
            raise ValueError("HERMES_WORKUP_TESTS_INVALID")
        return self


class AIAdapter(Protocol):
    async def analyze(self, payload: dict[str, Any], key: str) -> AIResponse: ...


class HermesAdapter(Protocol):
    async def assess(self, payload: dict[str, Any], key: str) -> HermesResponse: ...
