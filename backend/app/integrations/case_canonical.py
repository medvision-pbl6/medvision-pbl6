"""ClinicalCase JCS digest profile; see CLINICAL_CASE_CANONICALIZATION_V1.md."""
from __future__ import annotations

import hashlib
import math
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import rfc8785

SET_SORT_KEYS = {
    "study_refs": ("study_id",), "current_studies": ("study_id",),
    "image_refs": ("study_id", "image_id"),
    "ai_result_refs": ("study_id", "ai_result_id"),
    "prior_study_refs": ("study_id",), "selected_prior_studies": ("study_id",),
    "laboratory_refs": ("record_id",), "document_refs": ("record_id",),
    "record_refs": ("record_id",),
}
UUID_LIST_KEYS = {"image_ids", "ai_result_ids", "record_refs"}
TIMESTAMP_KEYS = {"created_at", "observed_at", "acquired_at", "opened_at", "closed_at", "attested_at"}
AI_REQUEST_FIELDS = ("schema_version", "patient_id", "case_id", "study_id", "image_id", "ai_run_id", "input")
HERMES_REQUEST_FIELDS = (
    "schema_version", "patient_id", "case_id", "clinical_snapshot_id", "clinical_snapshot_digest",
    "evidence_set_id", "evidence_set_revision", "evidence_set_digest", "current_studies",
    "selected_prior_studies", "clinical_snapshot", "hermes_run_id",
)


def _utc_instant(value: str | datetime) -> str:
    instant = value if isinstance(value, datetime) else datetime.fromisoformat(value)
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("timestamp must include timezone")
    return instant.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def normalize(value: Any, key: str | None = None) -> Any:
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, datetime):
        return _utc_instant(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("non-finite JSON number")
        return value
    if isinstance(value, dict):
        if not all(isinstance(k, str) for k in value):
            raise ValueError("JSON keys must be strings")
        return {k: normalize(v, k) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        result = [normalize(v, key[:-1] if key in UUID_LIST_KEYS else None) for v in value]
        if key == "record_refs" and all(isinstance(item, str) for item in result):
            result.sort()
            if len(set(result)) != len(result):
                raise ValueError("duplicate record reference")
        elif key in SET_SORT_KEYS:
            fields = SET_SORT_KEYS[key]
            result.sort(key=lambda item: tuple(item[field] for field in fields))
            if len({tuple(item[field] for field in fields) for item in result}) != len(result):
                raise ValueError(f"duplicate {key} reference")
        elif key in UUID_LIST_KEYS:
            result.sort()
            if len(set(result)) != len(result):
                raise ValueError(f"duplicate {key} reference")
        return result
    if isinstance(value, str) and key in TIMESTAMP_KEYS:
        return _utc_instant(value)
    if isinstance(value, str) and key is not None and (key.endswith("_id") or key == "record_id"):
        return str(UUID(value))
    return value


def canonical_bytes(payload: dict[str, Any], *, exclude_own_digest: bool = False) -> bytes:
    content = {k: v for k, v in payload.items() if not (exclude_own_digest and k == "content_sha256")}
    return rfc8785.dumps(normalize(content))


def content_sha256(payload: dict[str, Any], *, exclude_own_digest: bool = True) -> str:
    return hashlib.sha256(canonical_bytes(payload, exclude_own_digest=exclude_own_digest)).hexdigest()


def request_semantics(request: dict[str, Any], *, service: str) -> dict[str, Any]:
    fields = AI_REQUEST_FIELDS if service == "ai" else HERMES_REQUEST_FIELDS if service == "hermes" else None
    if fields is None:
        raise ValueError("unknown service")
    result = {field: request[field] for field in fields}
    if service == "ai":
        result["input"] = {field: request["input"][field] for field in ("kind", "input_mode", "content_ref", "sha256")}
    return result


def request_sha256(request: dict[str, Any], *, service: str) -> str:
    return content_sha256(request_semantics(request, service=service), exclude_own_digest=False)
