"""Development-only bridge from a pinned synthetic E2 study to Hermes on the Mac.

The clinical Hermes routes and Case V2 persistence are deliberately untouched.
Only 14 numeric E2 decisions leave the backend; no patient, DICOM or notes do.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import stat
from typing import Annotated, Any, Literal
from urllib.parse import urlparse
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import DomainError
from app.db.base import utcnow
from app.integrations.canonical_v1 import CANONICAL_CLASSES
from app.modules.ai_results.models import AIFinding, AIResult, ModelVersion
from app.modules.audit.service import record
from app.modules.auth.dependencies import Actor, Db, require
from app.modules.hermes.models import HermesDemoRequest, HermesDemoWorkup
from app.modules.imaging.models import ImagingInstance
from app.modules.patients.models import Patient
from app.modules.studies.models import Study
from app.modules.studies.service import accessible_study

router = APIRouter(prefix="/studies", tags=["Hermes synthetic demo"])
Doctor = Annotated[Actor, Depends(require("reviews.write"))]
E2_CHECKPOINT = "cdbf31bec73904c334f39dd1bac3cd850cc1f3f43dc8a278b659109db12a804a"
E2_VERSION = "v4-e2-beta099-best-epoch-11"
MARKER = "SYNTHETIC — DEMO ONLY — NOT FOR CLINICAL USE"
WORKUP_CODES = frozenset({"CBC", "CRP", "SPUTUM_CULTURE", "ABG", "CHEST_CT"})
WORKUP_LABELS = {"CBC": "Công thức máu", "CRP": "CRP", "SPUTUM_CULTURE": "Cấy đờm",
                 "ABG": "Khí máu động mạch", "CHEST_CT": "CT ngực"}
WORKUP_REASONS = {
    "CBC": "Đánh giá số lượng bạch cầu (WBC) và Neutrophil để xác định đáp ứng nhiễm trùng cấp.",
    "CRP": "Định lượng protein phản ứng C để đo mức độ hoạt động viêm của tổn thương thâm nhiễm.",
    "SPUTUM_CULTURE": "Nhuộm soi vi sinh và cấy đờm tìm tác nhân vi khuẩn gây bệnh, loại trừ lao phổi (AFB).",
    "ABG": "Khí máu động mạch đánh giá trao đổi khí và phát hiện sớm suy hô hấp.",
    "CHEST_CT": "Chụp cắt lớp vi tính HRCT khảo sát chi tiết cấu trúc tổn thương mờ phổi.",
}


class RunInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    idempotency_key: UUID


class ApprovalInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    codes: list[str] = Field(min_length=1, max_length=5)


class ResultInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    code: Literal["CBC", "CRP", "SPUTUM_CULTURE", "ABG", "CHEST_CT"]
    result: Literal["NORMAL", "ABNORMAL", "INCONCLUSIVE"]


def _proposal(value: object, payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != {
            "profile", "uncertainty", "near_threshold_class_ids",
            "nonspecific_positive_class_ids", "candidates", "clinical_use_allowed"}:
        raise DomainError("HERMES_DEMO_PROPOSAL_INVALID", "Demo proposal invalid", 502)
    if (value["profile"] != "EDUCATIONAL_RULE_BASED_V1"
            or not isinstance(value["uncertainty"], str)
            or value["uncertainty"] not in {"REVIEW_REQUIRED", "NO_WORKUP_TRIGGER"}
            or value["clinical_use_allowed"] is not False
            or not isinstance(value["candidates"], list)):
        raise DomainError("HERMES_DEMO_PROPOSAL_INVALID", "Demo proposal invalid", 502)
    for field in ("near_threshold_class_ids", "nonspecific_positive_class_ids"):
        items = value[field]
        if not isinstance(items, list) or any(type(item) is not int or not 0 <= item < 14 for item in items):
            raise DomainError("HERMES_DEMO_PROPOSAL_INVALID", "Demo proposal invalid", 502)
    codes = []
    for item in value["candidates"]:
        if (not isinstance(item, dict) or set(item) != {"code", "label", "reason"}
                or not isinstance(item["code"], str) or item["code"] not in WORKUP_CODES
                or item["label"] != WORKUP_LABELS[item["code"]]
                or item["reason"] != WORKUP_REASONS[item["code"]]):
            raise DomainError("HERMES_DEMO_PROPOSAL_INVALID", "Demo proposal invalid", 502)
        codes.append(item["code"])
    expected_near = [item["class_id"] for item in payload["findings"]
                     if abs(item["score"] - item["threshold"]) <= 0.05]
    expected_nonspecific = [item["class_id"] for item in payload["findings"]
                            if item["name"] in {"Infiltration", "Lung Opacity", "Consolidation"}
                            and item["decision"] == "POSITIVE"]
    if (len(codes) != len(set(codes)) or len(codes) > 5
            or value["near_threshold_class_ids"] != expected_near
            or value["nonspecific_positive_class_ids"] != expected_nonspecific
            or value["uncertainty"] != ("REVIEW_REQUIRED" if expected_near or expected_nonspecific
                                        else "NO_WORKUP_TRIGGER")
            or set(codes) != (WORKUP_CODES if expected_near or expected_nonspecific else set())):
        raise DomainError("HERMES_DEMO_PROPOSAL_INVALID", "Demo proposal invalid", 502)
    return value


def _configured_study(study_id: UUID, actor: Actor) -> bool:
    configured = (settings.HERMES_DEMO_STUDY_ID or "").strip()
    wildcard = configured == "*"
    try:
        expected = None if wildcard else UUID(configured)
    except (ValueError, AttributeError):
        expected = None
    if (settings.APP_ENV != "development" or (not wildcard and expected != study_id)
            or "DOCTOR" not in actor.roles or not settings.HERMES_DEMO_BASE_URL
            or not settings.HERMES_DEMO_TOKEN_FILE):
        raise DomainError("HERMES_SYNTHETIC_DEMO_UNAVAILABLE", "Synthetic Hermes demo is unavailable", 404)
    return wildcard


def _channel_token() -> str:
    path = settings.HERMES_DEMO_TOKEN_FILE
    try:
        info = os.lstat(path)
        if (not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o600
                or not 32 <= info.st_size <= 128):
            raise ValueError
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        try:
            token = os.read(descriptor, 129).decode("ascii").strip()
        finally:
            os.close(descriptor)
        if len(token) != 64 or any(char not in "0123456789abcdef" for char in token):
            raise ValueError
        return token
    except (OSError, UnicodeError, ValueError):
        raise DomainError("HERMES_DEMO_CHANNEL_UNAVAILABLE", "Hermes demo channel unavailable", 503) from None


def _base_url() -> str:
    parsed = urlparse(settings.HERMES_DEMO_BASE_URL)
    if (parsed.scheme != "http" or parsed.hostname not in {"host.docker.internal", "127.0.0.1"}
            or parsed.port != 18762 or parsed.username or parsed.password
            or parsed.path not in ("", "/") or parsed.query or parsed.fragment):
        raise DomainError("HERMES_DEMO_ENDPOINT_INVALID", "Hermes demo endpoint invalid", 503)
    return f"http://{parsed.hostname}:18762"


async def _demo_payload(study_id: UUID, db: Db, actor: Doctor) -> dict[str, Any]:
    wildcard = _configured_study(study_id, actor)
    study = await accessible_study(db, study_id, actor)
    patient = await db.get(Patient, study.patient_id)
    if patient is None or (not wildcard and (
            not study.description.startswith("SYNTHETIC E2 WEB TEST ")
            or patient.code != "DEMO-P001"
            or patient.full_name != "Demo Patient 1")):
        raise DomainError("HERMES_DEMO_STUDY_NOT_SYNTHETIC", "Study is not the generated demo", 409)
    result = await db.scalar(select(AIResult).where(AIResult.study_id == study_id)
                             .order_by(AIResult.created_at.desc()))
    if (result is None or result.is_mock or not isinstance(result.provenance, dict)
            or result.provenance.get("provider") != "real"
            or result.provenance.get("checkpoint_sha256") != E2_CHECKPOINT
            or result.provenance.get("ordered_labels") != list(CANONICAL_CLASSES)):
        raise DomainError("HERMES_DEMO_E2_RESULT_REQUIRED", "Verified E2 demo result required", 409)
    model = await db.get(ModelVersion, result.model_version_id)
    if model is None or model.version != E2_VERSION or model.is_mock:
        raise DomainError("HERMES_DEMO_E2_MODEL_MISMATCH", "E2 model mismatch", 409)
    rows = list(await db.scalars(select(AIFinding).where(AIFinding.result_id == result.id)))
    images = list(await db.scalars(select(ImagingInstance).where(ImagingInstance.study_id == study_id)))
    image_ids = {image.id for image in images}
    by_label = {row.label: row for row in rows}
    if len(rows) != 14 or set(by_label) != set(CANONICAL_CLASSES) or not image_ids:
        raise DomainError("HERMES_DEMO_FINDINGS_INVALID", "E2 finding set invalid", 409)
    findings: list[dict[str, object]] = []
    for index, label in enumerate(CANONICAL_CLASSES):
        row = by_label[label]
        if (row.threshold is None or row.positive is None or row.instance_id not in image_ids
                or not math.isfinite(row.probability) or not math.isfinite(row.threshold)
                or not 0 <= row.probability <= 1 or not 0 <= row.threshold <= 1
                or row.positive != (row.probability >= row.threshold)):
            raise DomainError("HERMES_DEMO_FINDINGS_INVALID", "E2 finding set invalid", 409)
        findings.append({"class_id": index, "name": label, "score": float(row.probability),
                         "threshold": float(row.threshold),
                         "decision": "POSITIVE" if row.positive else "NEGATIVE"})
    return {"kind": "SYNTHETIC_E2_DEMO", "marker": "SYNTHETIC_E2_DEMO_ONLY",
            "model_version": E2_VERSION, "checkpoint_sha256": E2_CHECKPOINT,
            "findings": findings}


@router.get("/{study_id}/hermes-demo")
async def availability(study_id: UUID, db: Db, actor: Doctor) -> dict[str, object]:
    if "DOCTOR" not in actor.roles:
        raise DomainError("FORBIDDEN", "Doctor role required", 403)
    await accessible_study(db, study_id, actor)
    try:
        payload = await _demo_payload(study_id, db, actor)
    except DomainError as exc:
        if exc.code.startswith("HERMES_"):
            return {"available": False, "clinical_use_allowed": False}
        raise
    return {"available": True, "display_marker": MARKER,
            "model_version": payload["model_version"], "clinical_use_allowed": False}


async def _send_demo(payload: dict[str, Any], key: UUID, *, round_number: int) -> dict[str, Any]:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    expected_digest = hashlib.sha256(raw).hexdigest()
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(100, connect=3),
                                     follow_redirects=False, trust_env=False) as client:
            response = await client.post(_base_url() + "/v1/demo/e2", content=raw,
                                         headers={"Authorization": "Bearer " + _channel_token(),
                                                  "Content-Type": "application/json",
                                                  "Idempotency-Key": str(key)})
        response.raise_for_status()
        if len(response.content) > 16384:
            raise ValueError
        value = response.json()
    except (httpx.HTTPError, ValueError):
        raise DomainError("HERMES_DEMO_UNAVAILABLE", "Hermes demo service unavailable", 503) from None
    if (not isinstance(value, dict) or value.get("display_marker") != MARKER
            or value.get("clinical_use_allowed") is not False
            or value.get("input_sha256") != expected_digest
            or value.get("status") not in {"VERIFIED", "BLOCKED"}
            or not isinstance(value.get("code"), str)):
        raise DomainError("HERMES_DEMO_INVALID_RESPONSE", "Hermes demo response invalid", 502)
    if value["status"] == "VERIFIED" and (
        value.get("code") != "LIVE_SYNTHETIC_HERMES_TOOL_ROUND_TRIP_VERIFIED"
        or value.get("responses_posts") != 2 or value.get("completed_events") != 2
        or value.get("native_skill_view_calls") != 1 or value.get("wire_guard_receipts") != 2
        or not isinstance(value.get("message"), str) or not value["message"]
        or value.get("model") != "gpt-6.1-sol"
        or value.get("round_number") != round_number
    ):
        raise DomainError("HERMES_DEMO_INVALID_RESPONSE", "Hermes demo response invalid", 502)
    if value["status"] == "VERIFIED" and round_number == 1:
        _proposal(value.get("workup_proposal"), payload)
    return {"status": value["status"], "code": value["code"], "message": value.get("message", ""),
            "display_marker": MARKER, "model": value.get("model", "gpt-6.1-sol"),
            "input_sha256": expected_digest, "responses_posts": value.get("responses_posts"),
            "completed_events": value.get("completed_events"),
            "native_skill_view_calls": value.get("native_skill_view_calls"),
            "wire_guard_receipts": value.get("wire_guard_receipts"),
            "round_number": value.get("round_number"),
            "workup_proposal": value.get("workup_proposal") if round_number == 1 else None,
            "clinical_use_allowed": False}


async def _workup(db: Db, study_id: UUID, *, lock: bool = False) -> HermesDemoWorkup | None:
    query = select(HermesDemoWorkup).where(HermesDemoWorkup.study_id == study_id)
    return await db.scalar(query.with_for_update() if lock else query)


async def _workup_view(db: Db, row: HermesDemoWorkup) -> dict[str, object]:
    requests = list(await db.scalars(select(HermesDemoRequest)
                                    .where(HermesDemoRequest.workup_id == row.id)
                                    .order_by(HermesDemoRequest.code)))
    return {"id": str(row.id), "status": row.status, "uncertainty": row.uncertainty,
            "source_sha256": row.source_sha256, "round1_message": row.round1_message,
            "round2_message": row.round2_message, "clinical_use_allowed": False,
            "requests": [{"code": item.code, "label": item.label, "reason": item.reason,
                          "status": item.status, "result_category": item.result_category}
                         for item in requests]}


@router.get("/{study_id}/hermes-demo/workup")
async def workup_state(study_id: UUID, db: Db, actor: Doctor) -> dict[str, object]:
    await _demo_payload(study_id, db, actor)
    row = await _workup(db, study_id)
    return {"workup": await _workup_view(db, row) if row else None,
            "clinical_use_allowed": False}


@router.post("/{study_id}/hermes-demo")
async def run_demo(study_id: UUID, body: RunInput, db: Db, actor: Doctor) -> dict[str, object]:
    payload = await _demo_payload(study_id, db, actor)
    if db is not None:
        if await _workup(db, study_id, lock=False):
            raise DomainError("HERMES_DEMO_ALREADY_STARTED", "Demo workup already started", 409)
        if isinstance(db, AsyncSession):
            # End read transaction so zero PostgreSQL row locks/sessions sit open during external HTTP I/O.
            await db.rollback()
    result = await _send_demo(payload, body.idempotency_key, round_number=1)
    if result["status"] == "VERIFIED" and db is not None:
        await db.scalar(select(Study).where(Study.id == study_id).with_for_update())
        if await _workup(db, study_id, lock=True):
            raise DomainError("HERMES_DEMO_ALREADY_STARTED", "Demo workup already started", 409)
        source = await db.scalar(select(AIResult).where(AIResult.study_id == study_id)
                                 .order_by(AIResult.created_at.desc()))
        if source is None:
            raise DomainError("HERMES_DEMO_E2_RESULT_REQUIRED", "Verified E2 demo result required", 409)
        proposal = _proposal(result["workup_proposal"], payload)
        row = HermesDemoWorkup(study_id=study_id, ai_result_id=source.id,
                               source_sha256=result["input_sha256"], status="PROPOSED",
                               uncertainty=proposal["uncertainty"],
                               round1_message=result["message"], round2_message="",
                               round2_input_sha256="")
        try:
            db.add(row)
            await db.flush()
            for candidate in proposal["candidates"]:
                db.add(HermesDemoRequest(workup_id=row.id, code=candidate["code"],
                                         label=candidate["label"], reason=candidate["reason"],
                                         status="CANDIDATE", result_category=""))
            await db.commit()
        except IntegrityError:
            await db.rollback()
            raise DomainError("HERMES_DEMO_ALREADY_STARTED", "Demo workup already started", 409) from None
    return result


@router.post("/{study_id}/hermes-demo/workup/approve")
async def approve_workup(study_id: UUID, body: ApprovalInput, db: Db, actor: Doctor) -> dict[str, object]:
    await _demo_payload(study_id, db, actor)
    row = await _workup(db, study_id, lock=True)
    if row is None or row.status != "PROPOSED" or row.uncertainty != "REVIEW_REQUIRED":
        raise DomainError("HERMES_DEMO_WORKUP_STATE_INVALID", "Workup is not awaiting approval", 409)
    requested = set(body.codes)
    requests = list(await db.scalars(select(HermesDemoRequest)
                                    .where(HermesDemoRequest.workup_id == row.id)))
    if len(requested) != len(body.codes) or not requested.issubset({item.code for item in requests}):
        raise DomainError("HERMES_DEMO_SELECTION_INVALID", "Invalid demo test selection", 422)
    for item in requests:
        item.status = "APPROVED" if item.code in requested else "DECLINED"
    row.status = "APPROVED"
    row.approved_by = actor.id
    row.approved_at = utcnow()
    record(db, actor.id, "hermes_demo.workup_approved", "hermes_demo_workup", row.id, study_id)
    await db.commit()
    return await _workup_view(db, row)


@router.post("/{study_id}/hermes-demo/workup/results")
async def record_demo_result(study_id: UUID, body: ResultInput, db: Db, actor: Doctor) -> dict[str, object]:
    await _demo_payload(study_id, db, actor)
    row = await _workup(db, study_id, lock=True)
    if row is None or row.status != "APPROVED":
        raise DomainError("HERMES_DEMO_WORKUP_STATE_INVALID", "Workup is not awaiting results", 409)
    requests = list(await db.scalars(select(HermesDemoRequest)
                                    .where(HermesDemoRequest.workup_id == row.id)))
    item = next((value for value in requests if value.code == body.code), None)
    if item is None or item.status != "APPROVED":
        raise DomainError("HERMES_DEMO_RESULT_NOT_APPROVED", "Test was not approved or result already recorded", 409)
    item.status = "RESULTED"
    item.result_category = body.result
    item.entered_by = actor.id
    item.entered_at = utcnow()
    if all(value.status in {"RESULTED", "DECLINED"} for value in requests):
        row.status = "RESULTS_READY"
    record(db, actor.id, "hermes_demo.result_recorded", "hermes_demo_request", item.id, study_id)
    await db.commit()
    return await _workup_view(db, row)


@router.post("/{study_id}/hermes-demo/workup/reassess")
async def reassess_workup(study_id: UUID, body: RunInput, db: Db, actor: Doctor) -> dict[str, object]:
    payload = await _demo_payload(study_id, db, actor)
    row = await _workup(db, study_id, lock=False)
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    expected_source_sha = hashlib.sha256(raw).hexdigest()
    if row is None or row.status != "RESULTS_READY" or row.source_sha256 != expected_source_sha:
        raise DomainError("HERMES_DEMO_WORKUP_STATE_INVALID", "Verified results are required", 409)
    requests = list(await db.scalars(select(HermesDemoRequest)
                                    .where(HermesDemoRequest.workup_id == row.id)))
    results = sorted(({"code": item.code, "result": item.result_category}
                      for item in requests if item.status == "RESULTED"), key=lambda item: item["code"])
    if not results or len(results) != len([item for item in requests if item.status != "DECLINED"]):
        raise DomainError("HERMES_DEMO_WORKUP_STATE_INVALID", "All approved results are required", 409)
    second = {**payload, "round_number": 2, "prior_input_sha256": row.source_sha256,
              "workup_results": results}
    if isinstance(db, AsyncSession):
        await db.rollback()
    result = await _send_demo(second, body.idempotency_key, round_number=2)
    if result["status"] == "VERIFIED":
        locked = await _workup(db, study_id, lock=True)
        if locked is None or locked.status != "RESULTS_READY" or locked.source_sha256 != expected_source_sha:
            raise DomainError("HERMES_DEMO_WORKUP_STATE_INVALID", "Verified results are required", 409)
        locked.round2_message = result["message"]
        locked.round2_input_sha256 = result["input_sha256"]
        locked.status = "REASSESSED"
        locked.reassessed_by = actor.id
        locked.reassessed_at = utcnow()
        record(db, actor.id, "hermes_demo.reassessed", "hermes_demo_workup", locked.id, study_id)
        await db.commit()
    return result


@router.post("/{study_id}/hermes-demo/workup/reset")
async def reset_workup(study_id: UUID, db: Db, actor: Doctor) -> dict[str, object]:
    await _demo_payload(study_id, db, actor)
    row = await _workup(db, study_id, lock=True)
    if row is not None:
        await db.execute(delete(HermesDemoRequest).where(HermesDemoRequest.workup_id == row.id))
        await db.delete(row)
        await db.commit()
    return {"status": "RESET", "clinical_use_allowed": False}

