"""Versioned nonclinical handoff around the M2 synthetic planner.

No production EvidenceSet, SIWC session, provider, or clinical result is created here.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import uuid
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from hermes.app.case_v2_offline import (
    CaseFixture, CaseOfflineError, DISPLAY_MARKER, FIXTURES, SECTIONS,
    _run_one, plan_fixture, skill_catalog, synthetic_fixture,
)
from hermes.app.llm.observation import sha256
from hermes.app import local_runtime


CONTRACT_VERSION = "1.0"
HEX = r"^[0-9a-f]{64}$"
MAX_REQUEST_BYTES = 128 * 1024


class StrictHandoff(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class HandoffRequest(StrictHandoff):
    contract_version: Literal["1.0"]
    case_v2_version: Literal["2.0"]
    mode: Literal["SYNTHETIC_DEMO", "PRODUCTION_TRUSTED"]
    fixture: CaseFixture | None = None
    claimed_evidence_set_id: uuid.UUID | None = None
    claimed_evidence_set_digest: str | None = Field(default=None, pattern=HEX)
    run_offline: bool = False

    @model_validator(mode="after")
    def mode_boundary(self) -> HandoffRequest:
        if self.mode == "SYNTHETIC_DEMO":
            if self.fixture is None or self.claimed_evidence_set_id is not None or self.claimed_evidence_set_digest is not None:
                raise ValueError("SYNTHETIC_REQUEST_BOUNDARY")
        elif self.fixture is not None or self.run_offline:
            raise ValueError("PRODUCTION_EXECUTION_UNAVAILABLE")
        return self


class CanonicalCheck(StrictHandoff):
    status: Literal["CANONICAL_MOCK_AI_RESULT_VALIDATED", "CANONICAL_VALIDATION_UNAVAILABLE", "CANONICAL_VALIDATION_FAILED", "NOT_RUN"]
    blocker: str | None = None
    canonical_mock_ai_result_sha256: list[str] = Field(default_factory=list)


class FindingDecision(StrictHandoff):
    class_id: int
    name: str
    decision: Literal["POSITIVE", "NEGATIVE"]
    provided: bool
    verified: bool
    source: Literal["IMAGE_MODEL"]


class ImageDecision(StrictHandoff):
    study_id: uuid.UUID
    image_id: uuid.UUID
    ai_result_id: uuid.UUID
    image_sha256: str = Field(pattern=HEX)
    result_sha256: str = Field(pattern=HEX)
    is_mock: Literal[True] = True
    findings: list[FindingDecision] = Field(min_length=14, max_length=14)


class StageState(StrictHandoff):
    skill_id: str
    reference: str
    skill_sha256: str = Field(pattern=HEX)
    reference_sha256: str = Field(pattern=HEX)
    image_ids: list[uuid.UUID]
    status: Literal["PLANNED", "OFFLINE_NATIVE_TOOL_ROUND_TRIP"]


class HandoffResponse(StrictHandoff):
    contract_version: Literal["1.0"] = "1.0"
    case_v2_version: Literal["2.0"] = "2.0"
    mode: Literal["SYNTHETIC_DEMO", "PRODUCTION_TRUSTED", "INVALID"]
    status: Literal["SYNTHETIC_PLAN_READY", "OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED", "BLOCKED", "INVALID"]
    code: str
    display_marker: Literal["SYNTHETIC — DEMO ONLY — NOT FOR CLINICAL USE"] = DISPLAY_MARKER
    clinical_use_allowed: Literal[False] = False
    evidence_trust_state: Literal["MOCK_EXCLUDED", "UNVERIFIED", "INVALID"]
    immutable_evidence_set_created: Literal[False] = False
    case_hermes_run_completed: Literal[False] = False
    signed_or_released_report_created: Literal[False] = False
    canonical_validation: CanonicalCheck
    blockers: list[str] = Field(default_factory=list)
    fixture_sha256: str | None = Field(default=None, pattern=HEX)
    plan_sha256: str | None = Field(default=None, pattern=HEX)
    catalog_sha256: str | None = Field(default=None, pattern=HEX)
    images: list[ImageDecision] = Field(default_factory=list)
    section_availability: dict[str, Literal["PRESENT", "MISSING", "UNKNOWN"]] = Field(default_factory=dict)
    selected_skills: list[str] = Field(default_factory=list)
    excluded_skills: dict[str, str] = Field(default_factory=dict)
    stages: list[StageState] = Field(default_factory=list)
    fake_responses_posts: int = 0
    native_skill_view_calls: int = 0
    wire_receipts: int = 0


def _canonical_mock_check(fixture: CaseFixture) -> CanonicalCheck:
    """Exercise the actual backend AIResult validator and JCS if installed."""
    if importlib.util.find_spec("rfc8785") is None:
        return CanonicalCheck(status="CANONICAL_VALIDATION_UNAVAILABLE",
                              blocker="rfc8785 is absent from this Python interpreter; backend canonical_v2.py cannot import")
    try:
        from backend.app.integrations.canonical_v2 import AIAnalyzeResultV2
        from backend.app.integrations.case_canonical import content_sha256
        digests = []
        for image in fixture.images:
            raw = image.model_dump(mode="json", exclude={"image_sha256", "result_sha256"})
            validated = AIAnalyzeResultV2.model_validate_json(json.dumps(raw, allow_nan=False))
            if validated.is_mock is not True:
                raise ValueError("mock AI result expected")
            digests.append(content_sha256(validated.model_dump(mode="json"), exclude_own_digest=False))
        return CanonicalCheck(status="CANONICAL_MOCK_AI_RESULT_VALIDATED",
                              canonical_mock_ai_result_sha256=digests)
    except (ImportError, ModuleNotFoundError) as error:
        name = getattr(error, "name", None) or type(error).__name__
        return CanonicalCheck(status="CANONICAL_VALIDATION_UNAVAILABLE",
                              blocker=f"backend canonical_v2.py import requires missing module: {name}")
    except (ValidationError, ValueError):
        return CanonicalCheck(status="CANONICAL_VALIDATION_FAILED",
                              blocker="Backend canonical AIResult V2 validation or JCS digest failed")


def _unavailable_canonical() -> CanonicalCheck:
    if importlib.util.find_spec("rfc8785") is None:
        return CanonicalCheck(status="CANONICAL_VALIDATION_UNAVAILABLE",
                              blocker="rfc8785 is absent from this Python interpreter; backend canonical_v2.py cannot import")
    return CanonicalCheck(status="NOT_RUN", blocker="No verified immutable EvidenceSet payload was supplied")


def _blocked(mode: Literal["PRODUCTION_TRUSTED", "INVALID"], code: str,
             blockers: list[str]) -> HandoffResponse:
    return HandoffResponse(mode=mode, status="BLOCKED" if mode == "PRODUCTION_TRUSTED" else "INVALID",
                           code=code, evidence_trust_state="UNVERIFIED" if mode == "PRODUCTION_TRUSTED" else "INVALID",
                           canonical_validation=_unavailable_canonical(), blockers=blockers)


def evaluate(request: HandoffRequest, *, fixture_name: str | None = None,
             output_dir: Path | None = None) -> HandoffResponse:
    """Only a validated synthetic fixture can reach the M2 offline runner."""
    if request.mode == "PRODUCTION_TRUSTED":
        claimed = request.claimed_evidence_set_id is not None or request.claimed_evidence_set_digest is not None
        return _blocked("PRODUCTION_TRUSTED",
                        "TRUSTED_EVIDENCE_UNVERIFIED" if claimed else "IMMUTABLE_EVIDENCE_REQUIRED",
                        ["TRUSTED_EVIDENCE_UNVERIFIED" if claimed else "IMMUTABLE_EVIDENCE_REQUIRED",
                         "CANONICAL_VALIDATION_UNAVAILABLE" if importlib.util.find_spec("rfc8785") is None
                         else "IMMUTABLE_EVIDENCE_VALIDATION_NOT_RUN",
                         "SKILL_CONTRACT_VERSION_UNSUPPORTED"])

    fixture = request.fixture
    assert fixture is not None  # enforced by the typed request
    catalog = skill_catalog()
    plan = plan_fixture(fixture, catalog)
    for stage in plan["stages"]:
        skill = local_runtime.FROZEN / stage["skill_id"] / "SKILL.md"
        reference = local_runtime.FROZEN / stage["skill_id"] / stage["reference"]
        if sha256(skill.read_bytes()) != stage["skill_sha256"] or sha256(reference.read_bytes()) != stage["reference_sha256"]:
            raise CaseOfflineError("FROZEN_SKILL_REFERENCE_CHANGED")
    summary = None
    if request.run_offline:
        fixture_name = fixture_name or next((name for name in FIXTURES
                                             if synthetic_fixture(name) == fixture), None)
        if fixture_name not in FIXTURES or synthetic_fixture(fixture_name) != fixture:
            raise CaseOfflineError("OFFLINE_RUN_REQUIRES_EXACT_BUILTIN_FIXTURE")
        summary = _run_one(fixture_name, output_dir or local_runtime.ROOT / ".runtime/hermes-case-v2")
        if summary["plan_sha256"] != plan["plan_sha256"]:
            raise CaseOfflineError("HANDOFF_PLAN_SUMMARY_MISMATCH")
    images = [ImageDecision(study_id=image.study_id, image_id=image.image_id,
                            ai_result_id=image.ai_result_id, image_sha256=image.image_sha256,
                            result_sha256=image.result_sha256,
                            findings=[FindingDecision(class_id=item.class_id, name=item.name,
                                                      decision=item.decision, provided=item.provided,
                                                      verified=item.verified, source=item.source)
                                      for item in image.findings])
              for image in fixture.images]
    stage_results = summary["stage_status"] if summary else []
    stages = [StageState(skill_id=stage["skill_id"], reference=stage["reference"],
                         skill_sha256=stage["skill_sha256"], reference_sha256=stage["reference_sha256"],
                         image_ids=[uuid.UUID(value) for value in stage["image_ids"]],
                         status=stage_results[index]["status"] if summary else "PLANNED")
              for index, stage in enumerate(plan["stages"])]
    canonical = _canonical_mock_check(fixture)
    return HandoffResponse(mode="SYNTHETIC_DEMO",
                           status="OFFLINE_SYNTHETIC_REHEARSAL_COMPLETED" if summary else "SYNTHETIC_PLAN_READY",
                           code="OFFLINE_SYNTHETIC_REHEARSAL" if summary else "SYNTHETIC_PLAN",
                           evidence_trust_state="MOCK_EXCLUDED", canonical_validation=canonical,
                           blockers=["M2_PRODUCTION_CASE_V2_BLOCKED", "SKILL_CONTRACT_VERSION_UNSUPPORTED"],
                           fixture_sha256=fixture.fixture_sha256, plan_sha256=plan["plan_sha256"],
                           catalog_sha256=catalog["digest"], images=images,
                           section_availability={name: getattr(fixture.sections, name).availability for name in SECTIONS},
                           selected_skills=plan["selected_skills"], excluded_skills=plan["excluded_skills"],
                           stages=stages, fake_responses_posts=summary["fake_posts"] if summary else 0,
                           native_skill_view_calls=summary["native_skill_view_calls"] if summary else 0,
                           wire_receipts=summary["wire_receipts"] if summary else 0)


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def read_request(path: Path) -> HandoffRequest:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_REQUEST_BYTES:
        raise ValueError("request path or size invalid")
    raw = path.read_bytes()
    if len(raw) > MAX_REQUEST_BYTES:
        raise ValueError("request too large")
    json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_unique_pairs,
               parse_constant=lambda _: (_ for _ in ()).throw(ValueError("non-finite JSON")))
    return HandoffRequest.model_validate_json(raw)


def _write(path: Path, value: BaseModel | dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = value.model_dump(mode="json") if isinstance(value, BaseModel) else value
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                         encoding="utf-8")
    temporary.replace(path)


def _schemas(output_dir: Path) -> None:
    _write(output_dir / "handoff-request.schema.json", HandoffRequest.model_json_schema())
    _write(output_dir / "handoff-response.schema.json", HandoffResponse.model_json_schema())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="hermes-local case-v2 handoff",
                                     description="Nonclinical versioned Case V2 synthetic handoff")
    parser.add_argument("action", choices=("handoff-schema", "handoff-evaluate", "handoff-smoke"))
    parser.add_argument("--request", type=Path)
    parser.add_argument("--output-dir", type=Path,
                        default=local_runtime.ROOT / ".runtime/hermes-case-v2/handoff-v1")
    args = parser.parse_args(argv)
    try:
        if args.action == "handoff-schema":
            _schemas(args.output_dir)
            result: dict[str, object] = {"status": "HANDOFF_SCHEMA_WRITTEN", "contract_version": CONTRACT_VERSION}
        elif args.action == "handoff-evaluate":
            if args.request is None:
                raise ValueError("request required")
            request = read_request(args.request)
            response = evaluate(request)
            _write(args.output_dir / "response.json", response)
            result = response.model_dump(mode="json")
        else:
            _schemas(args.output_dir)
            summaries: dict[str, object] = {}
            for name in FIXTURES:
                request = HandoffRequest(contract_version="1.0", case_v2_version="2.0",
                                         mode="SYNTHETIC_DEMO", fixture=synthetic_fixture(name),
                                         run_offline=True)
                _write(args.output_dir / name / "request.json", request)
                response = evaluate(request, fixture_name=name, output_dir=args.output_dir / "m2")
                _write(args.output_dir / name / "response.json", response)
                summaries[name] = {"status": response.status, "stages": len(response.stages),
                                   "fake_posts": response.fake_responses_posts,
                                   "native_skill_view_calls": response.native_skill_view_calls,
                                   "clinical_use_allowed": response.clinical_use_allowed}
            production = HandoffRequest(contract_version="1.0", case_v2_version="2.0",
                                        mode="PRODUCTION_TRUSTED")
            _write(args.output_dir / "blocked-production-request.json", production)
            blocked = evaluate(production)
            _write(args.output_dir / "blocked-production-response.json", blocked)
            result = {"status": "M3_HANDOFF_SMOKE_COMPLETED", "contract_version": CONTRACT_VERSION,
                      "fixtures": summaries, "production_status": blocked.status,
                      "clinical_use_allowed": False}
            _write(args.output_dir / "smoke-summary.json", result)
        print(json.dumps(result, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
        return 0
    except (ValueError, ValidationError, json.JSONDecodeError, UnicodeError):
        response = _blocked("INVALID", "INVALID_HANDOFF_REQUEST", ["INVALID_HANDOFF_REQUEST"])
        print(response.model_dump_json())
        return 4
    except CaseOfflineError as error:
        response = _blocked("INVALID", error.code, [error.code])
        print(response.model_dump_json())
        return 4
    except (OSError, RuntimeError):
        response = _blocked("INVALID", "HANDOFF_LOCAL_ERROR", ["HANDOFF_LOCAL_ERROR"])
        print(response.model_dump_json())
        return 5


if __name__ == "__main__":
    raise SystemExit(main())
