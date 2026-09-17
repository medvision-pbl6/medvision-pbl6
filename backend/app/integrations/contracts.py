from typing import Any, Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Localization(Contract):
    instance_id: UUID
    kind: Literal["BOX"] = "BOX"
    frame: int = Field(default=0, ge=0)
    x: float = Field(ge=0)
    y: float = Field(ge=0)
    width: float = Field(gt=0)
    height: float = Field(gt=0)


class Finding(Contract):
    label: str = Field(min_length=1, max_length=200)
    probability: float = Field(ge=0, le=1)
    description: str = Field(default="", max_length=10000)
    localizations: list[Localization] = Field(default_factory=list, max_length=100)


class AIResponse(Contract):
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


class HermesResponse(Contract):
    service_version: str = Field(min_length=1, max_length=100)
    assessment: str = Field(max_length=20000)
    draft_report: str = Field(max_length=30000)
    evidence: list[Evidence] = Field(default_factory=list, max_length=100)
    missing_data: list[MissingData] = Field(default_factory=list, max_length=30)
    is_mock: bool = False


class AIAdapter(Protocol):
    async def analyze(self, payload: dict[str, Any], key: str) -> AIResponse: ...


class HermesAdapter(Protocol):
    async def assess(self, payload: dict[str, Any], key: str) -> HermesResponse: ...
