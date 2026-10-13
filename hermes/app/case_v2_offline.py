"""Synthetic Case V2-shaped planning and pinned Hermes rehearsal.

This module never constructs a production EvidenceSet or reads SIWC state.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Literal
from unittest.mock import patch

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.integrations.canonical_v1 import (
    AIFindingV1, AIModelMetadata, CANONICAL_CLASSES, NoFindingPolicyV1,
)
from hermes.app import local_runtime
from hermes.app.llm.observation import FrozenFile, StageBinding, sha256
from hermes.app.llm.siwc import AccessGrant, SYNTHETIC_FORMAT
from hermes.app.native_boundary import NativePlan, NativeResponsesPolicy, native_scope, payload_digest


MARKER = "SYNTHETIC_DEMO_ONLY"
DISPLAY_MARKER = "SYNTHETIC — DEMO ONLY — NOT FOR CLINICAL USE"
CATALOG_SHA = "3ad294e7149bb91db512de13ac44e622ebc4d9f33f577d1c3155d820f3d2ba5c"
CORE = ("medvision-evidence-fusion", "medvision-safety-check", "medvision-disease-analysis")
FIXTURES = ("zero-positive", "one-positive", "multi-positive", "unknown-missing")
SECTIONS = ("demographics", "clinician_request", "symptoms", "history",
            "risk_factors", "vitals", "laboratory")
FIXTURE_NAMESPACE = uuid.UUID("90000000-0000-4000-8000-000000000002")


class CaseOfflineError(ValueError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _id(label: str) -> str:
    return str(uuid.uuid5(FIXTURE_NAMESPACE, label))


class StrictFixture(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class SectionFixture(StrictFixture):
    availability: Literal["PRESENT", "MISSING", "UNKNOWN"]
    provided: bool
    verified: bool
    source: Literal["USER_PROVIDED"]
    record_refs: list[uuid.UUID]
    observed_at: None
    value: str | None

    @model_validator(mode="after")
    def consistency(self) -> SectionFixture:
        if self.verified or self.record_refs or self.observed_at is not None:
            raise ValueError("SYNTHETIC_SECTION_PROVENANCE_INVALID")
        if self.availability == "PRESENT":
            if not self.provided or self.value != MARKER:
                raise ValueError("SYNTHETIC_SECTION_INVALID")
        elif self.provided or self.value is not None:
            raise ValueError("SYNTHETIC_SECTION_MISSINGNESS_INVALID")
        return self


class SectionsFixture(StrictFixture):
    demographics: SectionFixture
    clinician_request: SectionFixture
    symptoms: SectionFixture
    history: SectionFixture
    risk_factors: SectionFixture
    vitals: SectionFixture
    laboratory: SectionFixture


class ImageFixture(StrictFixture):
    schema_version: Literal["2.0"]
    patient_id: uuid.UUID
    case_id: uuid.UUID
    study_id: uuid.UUID
    image_id: uuid.UUID
    ai_run_id: uuid.UUID
    ai_result_id: uuid.UUID
    image_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    result_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    model: AIModelMetadata
    findings: list[AIFindingV1] = Field(min_length=14, max_length=14)
    no_finding_policy: NoFindingPolicyV1
    status: Literal["COMPLETED"]
    is_mock: Literal[True]

    @model_validator(mode="after")
    def exact_image_result(self) -> ImageFixture:
        if (tuple(f.class_id for f in self.findings) != tuple(range(14))
                or tuple(f.name for f in self.findings) != CANONICAL_CLASSES
                or self.image_sha256 != hashlib.sha256(
                    (MARKER + ":" + str(self.image_id)).encode()).hexdigest()
                or self.result_sha256 != _digest(self.model_dump(
                    mode="json", exclude={"result_sha256"}))):
            raise ValueError("SYNTHETIC_IMAGE_EVIDENCE_INVALID")
        return self


class CaseFixture(StrictFixture):
    schema_version: Literal["2.0"]
    marker: Literal["SYNTHETIC_DEMO_ONLY"]
    case_id: uuid.UUID
    patient_id: uuid.UUID
    images: list[ImageFixture] = Field(min_length=1, max_length=4)
    sections: SectionsFixture
    fixture_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def exact_case(self) -> CaseFixture:
        if (len({image.image_id for image in self.images}) != len(self.images)
                or len({image.ai_result_id for image in self.images}) != len(self.images)
                or any(image.case_id != self.case_id or image.patient_id != self.patient_id
                       for image in self.images)
                or self.fixture_sha256 != _digest(self.model_dump(
                    mode="json", exclude={"fixture_sha256"}))):
            raise ValueError("SYNTHETIC_CASE_DIGEST_OR_SCOPE_INVALID")
        return self


def _finding(index: int, positive: bool) -> dict[str, object]:
    score = 0.9 if positive else 0.1
    return {"class_id": index, "name": CANONICAL_CLASSES[index], "score": score,
            "threshold": 0.5, "margin": score - 0.5,
            "decision": "POSITIVE" if positive else "NEGATIVE",
            "confidence_band": "CLEAR_POSITIVE" if positive else "CLEAR_NEGATIVE",
            "source": "IMAGE_MODEL", "provided": True, "verified": False, "visualizations": []}


def synthetic_fixture(name: str) -> CaseFixture:
    if name not in FIXTURES:
        raise CaseOfflineError("SYNTHETIC_FIXTURE_UNKNOWN")
    positive_sets = {
        "zero-positive": [()], "one-positive": [(3,)],
        "multi-positive": [(3, 10), (4, 7)], "unknown-missing": [()],
    }[name]
    case_id = _id(name + ":case")
    patient_id = _id(name + ":patient")
    images: list[dict[str, object]] = []
    for position, positives in enumerate(positive_sets):
        stem = name + ":" + str(position)
        image_id = _id(stem + ":image")
        image: dict[str, object] = {
            "schema_version": "2.0", "case_id": case_id, "patient_id": patient_id,
            "study_id": _id(stem + ":study"), "image_id": image_id,
            "ai_run_id": _id(stem + ":run"), "ai_result_id": _id(stem + ":result"),
            "image_sha256": hashlib.sha256((MARKER + ":" + image_id).encode()).hexdigest(),
            "model": {"name": "SYNTHETIC_MODEL", "version": "offline-1",
                      "weights_sha256": "0" * 64, "preprocessing_version": "synthetic-1",
                      "threshold_version": "synthetic-1", "score_calibrated_as_probability": False},
            "findings": [_finding(i, i in positives) for i in range(14)],
            "no_finding_policy": {"state": "NO_FINDING_MISSING",
                                  "disease_exclusion_supported": False},
            "status": "COMPLETED", "is_mock": True,
        }
        image["result_sha256"] = _digest(image)
        images.append(image)
    sections: dict[str, dict[str, object]] = {}
    for section in SECTIONS:
        availability = ("UNKNOWN" if section == "symptoms" else "MISSING"
                        if section == "laboratory" else "PRESENT") if name == "unknown-missing" else "PRESENT"
        sections[section] = {"availability": availability, "provided": availability == "PRESENT",
                             "verified": False, "source": "USER_PROVIDED", "record_refs": [],
                             "observed_at": None, "value": MARKER if availability == "PRESENT" else None}
    raw: dict[str, object] = {"schema_version": "2.0", "marker": MARKER,
                              "case_id": case_id, "patient_id": patient_id,
                              "images": images, "sections": sections}
    raw["fixture_sha256"] = _digest(raw)
    return CaseFixture.model_validate_json(json.dumps(raw))


def skill_catalog(root: Path = local_runtime.FROZEN) -> dict[str, object]:
    files = sorted(path for path in root.rglob("*") if path.is_file())
    names = [path.parent.name for path in root.glob("*/SKILL.md")]
    finding_ids = {"medvision-" + re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
                   for name in CANONICAL_CLASSES}
    if (root.is_symlink() or len(files) != 81
            or len(names) != 17 or set(names) != set(CORE) | finding_ids):
        raise CaseOfflineError("FROZEN_SKILL_CATALOG_INVALID")
    digest = hashlib.sha256()
    inventory: dict[str, dict[str, str]] = {}
    for path in files:
        relative = path.relative_to(local_runtime.ROOT).as_posix()
        if path.is_symlink():
            raise CaseOfflineError("FROZEN_SKILL_BYTES_CHANGED")
        raw = path.read_bytes()
        file_hash = hashlib.sha256(raw).digest()
        digest.update(relative.encode() + b"\0" + file_hash)
        skill_id = path.relative_to(root).parts[0]
        inventory.setdefault(skill_id, {})[path.relative_to(root / skill_id).as_posix()] = file_hash.hex()
        if path.name == "SKILL.md":
            decoded = raw.decode("utf-8", "strict")
            if not decoded.startswith("---\n") or not re.search(
                    rf"(?m)^name: {re.escape(skill_id)}$", decoded.split("---", 2)[1]):
                raise CaseOfflineError("FROZEN_SKILL_METADATA_INVALID")
    if digest.hexdigest() != CATALOG_SHA:
        raise CaseOfflineError("FROZEN_SKILL_CATALOG_DIGEST_CHANGED")
    return {"digest": digest.hexdigest(), "files": inventory}


def plan_fixture(fixture: CaseFixture, catalog: dict[str, object]) -> dict[str, object]:
    positives: dict[int, list[str]] = {i: [] for i in range(14)}
    mapping: list[dict[str, object]] = []
    for image in fixture.images:
        selected = [finding.class_id for finding in image.findings if finding.decision == "POSITIVE"]
        for index in selected:
            positives[index].append(str(image.image_id))
        mapping.append({"study_id": str(image.study_id), "image_id": str(image.image_id),
                        "ai_result_id": str(image.ai_result_id),
                        "image_sha256": image.image_sha256, "result_sha256": image.result_sha256,
                        "positive_class_ids": selected})
    selected_findings = ["medvision-" + re.sub(r"[^a-z0-9]+", "-", CANONICAL_CLASSES[i].lower()).strip("-")
                         for i in range(14) if positives[i]]
    ordered = [CORE[0], *selected_findings, CORE[1], CORE[2]]
    files = catalog["files"]
    stages: list[dict[str, object]] = []
    for skill_id in ordered:
        ref = ("references/NO_FINDING_POLICY.md" if skill_id == CORE[0]
               else "references/references.md" if skill_id in selected_findings else "SKILL.md")
        if ref not in files[skill_id]:
            raise CaseOfflineError("FROZEN_SKILL_REFERENCE_MISSING")
        stages.append({"skill_id": skill_id, "reference": ref,
                       "skill_sha256": files[skill_id]["SKILL.md"],
                       "reference_sha256": files[skill_id][ref],
                       "image_ids": ([str(image.image_id) for image in fixture.images]
                                     if skill_id in CORE else
                                     [image_id for i in range(14)
                                      if skill_id == "medvision-" + re.sub(
                                          r"[^a-z0-9]+", "-", CANONICAL_CLASSES[i].lower()).strip("-")
                                      for image_id in positives[i]])})
    result: dict[str, object] = {
        "marker": MARKER, "display_marker": DISPLAY_MARKER,
        "schema_version": "2.0", "fixture_case_id": str(fixture.case_id),
        "fixture_sha256": fixture.fixture_sha256, "catalog_sha256": catalog["digest"],
        "selected_skills": ordered, "stages": stages, "image_to_findings": mapping,
        "section_availability": {name: getattr(fixture.sections, name).availability for name in SECTIONS},
        "excluded_skills": {"medvision-" + re.sub(r"[^a-z0-9]+", "-", CANONICAL_CLASSES[i].lower()).strip("-"):
                            "NO_POSITIVE_IMAGE_DECISION" for i in range(14) if not positives[i]},
        "safety_decision": "CANNOT_ASSESS_SYNTHETIC_ONLY",
        "clinical_candidate": "UNAPPROVED_SYNTHETIC_CANDIDATE",
        "immutable_evidence_set": "NOT_CREATED_MOCK_EVIDENCE_EXCLUDED",
    }
    result["plan_sha256"] = _digest(result)
    return result


def _stage_turn(pinned: Path, fixture: CaseFixture, plan: dict[str, object],
                stage: dict[str, object], position: int, *,
                _test_fault: str | None = None,
                _test_counts: dict[str, int] | None = None) -> dict[str, object]:
    if (position < 1 or position > len(plan.get("stages", ()))
            or plan["stages"][position - 1] != stage
            or plan.get("fixture_sha256") != fixture.fixture_sha256
            or plan.get("plan_sha256") != _digest({k: v for k, v in plan.items()
                                                   if k != "plan_sha256"})):
        raise CaseOfflineError("M2_STAGE_SCOPE_INVALID")
    import threading
    from datetime import datetime, timedelta, timezone
    import httpx
    from agent import process_bootstrap
    import agent.skill_commands as commands
    import agent.turn_api_call as api_call
    from run_agent import AIAgent
    import tools.skills_tool as skill_tool
    import hermes.app.llm.native_responses as bridge

    if not Path(api_call.__file__).resolve().is_relative_to(pinned):
        raise CaseOfflineError("WRONG_PINNED_AGENT_SOURCE")
    skill_id = stage["skill_id"]
    reference = stage["reference"]
    root = local_runtime.FROZEN
    skill_bytes = (root / skill_id / "SKILL.md").read_bytes()
    ref_bytes = (root / skill_id / reference).read_bytes()
    if sha256(skill_bytes) != stage["skill_sha256"] or sha256(ref_bytes) != stage["reference_sha256"]:
        raise CaseOfflineError("FROZEN_STAGE_BYTES_CHANGED")
    task_id = f"M2-TASK-{position}"
    session_id = f"M2-SESSION-{position}"
    with patch.object(skill_tool, "_skill_search_dirs", return_value=([root], [root], root)):
        preload, loaded, missing = commands.build_preloaded_skills_prompt([skill_id], task_id=task_id)
    raw_skill = skill_bytes.decode("utf-8", "strict")
    if loaded != [skill_id] or missing or preload.count(raw_skill) != 1:
        raise CaseOfflineError("NATIVE_PRELOAD_INCOMPLETE")
    system = DISPLAY_MARKER + "\n" + preload
    evidence_matrix = [{"study_id": str(image.study_id), "image_id": str(image.image_id),
                        "result_sha256": image.result_sha256,
                        "decisions": [finding.decision for finding in image.findings]}
                       for image in fixture.images]
    availability = {name: getattr(fixture.sections, name).availability for name in SECTIONS}
    user = (f"{MARKER} Case V2-shaped offline fixture {fixture.fixture_sha256}; "
            f"plan {plan['plan_sha256']}; stage {position}/{len(plan['stages'])} {skill_id}; "
            f"image citations {','.join(stage['image_ids']) or 'NONE'}; "
            f"per-image canonical class decisions {json.dumps(evidence_matrix, sort_keys=True, separators=(',', ':'))}; "
            f"section availability {json.dumps(availability, sort_keys=True, separators=(',', ':'))}; "
            f"read the exact scheduled skill file, then return synthetic status JSON only. "
            f"Do not infer a diagnosis or apply clinical policy.")
    tool_definition = {"type": "function", "function": skill_tool.SKILL_VIEW_SCHEMA}
    binding = StageBinding(str(fixture.case_id), f"M2-ATTEMPT-{position}", skill_id,
                           plan["plan_sha256"], fixture.fixture_sha256, position)
    turn = f"{session_id}:{task_id}:12345678"
    policy = NativeResponsesPolicy(system, user, time.monotonic() + 50,
                                   tool_schema_digest=payload_digest([tool_definition]))
    native = NativePlan(binding, "m2-case-v2-offline-v1", turn, turn + ":api:1", None,
                        (raw_skill,), root,
                        FrozenFile(skill_id, f"{skill_id}/SKILL.md", sha256(skill_bytes)),
                        FrozenFile(skill_id, f"{skill_id}/{reference}", sha256(ref_bytes)),
                        turn + ":api:2", None, (raw_skill,), responses_policy=policy)
    grant = AccessGrant(bridge.FAKE_BEARER, frozenset({"chatgpt.tokens.use.direct", "resource.invoke"}),
                        policy.model, "https://api.openai.com/v1", True, True,
                        datetime.now(timezone.utc) + timedelta(minutes=3))
    requests: list[int] = []
    reads: list[int] = []
    completed: list[int] = []
    call_id = f"call_M2_{position}"

    def fake_http(request: httpx.Request) -> httpx.Response:
        if request.method != "POST" or request.url.path != "/v1/responses" or len(requests) >= 2:
            raise CaseOfflineError("MOCK_REQUEST_DENIED")
        requests.append(1)
        index = len(requests)
        body = json.loads(request.content)
        if index == 2 and not any(item.get("type") == "function_call_output" and
                                  item.get("call_id") == call_id for item in body.get("input", [])):
            raise CaseOfflineError("MOCK_CONTINUATION_INVALID")
        call_arguments = {"name": skill_id,
                          "file_path": "references/UNSCHEDULED.md" if _test_fault == "wrong_file" else reference}
        output = ([{"id": f"fc_M2_{position}", "call_id": call_id, "type": "function_call",
                    "name": "other" if _test_fault == "wrong_tool" else "skill_view",
                    "namespace": "medvision_clinical",
                    "arguments": json.dumps(call_arguments, separators=(",", ":")),
                    "status": "completed"}] if index == 1 else
                  [{"type": "message", "id": f"msg_M2_{position}", "status": "completed",
                    "role": "assistant", "content": [{"type": "output_text",
                    "text": '{"status":"ok","message":"SYNTHETIC_DEMO_ONLY"}'}]}])
        response_id = f"resp_M2_{position}_{index}"
        response = {"id": response_id, "object": "response", "model": policy.model,
                    "status": "completed", "text": {"format": SYNTHETIC_FORMAT}, "output": output}
        if index == 1 and _test_fault == "missing_call_id":
            output[0].pop("call_id")
        if index == 1 and _test_fault == "wrong_model":
            response["model"] = "wrong-model"
        terminal = "response.completed"
        if index == 1 and _test_fault == "failed_terminal":
            terminal = "response.failed"
            response["status"] = "failed"
        events = [
            ("response.created", {"type": "response.created", "response": {
                "id": response_id, "status": "in_progress", "model": policy.model, "output": []}}),
            (terminal, {"type": terminal, "response": response}),
        ]
        if index == 2 and _test_fault == "missing_final":
            events = events[:1]
        if terminal == "response.completed" and len(events) == 2:
            completed.append(1)
        return httpx.Response(200, content="".join(
            "event: " + event + "\ndata: " + json.dumps(payload) + "\n\n"
            for event, payload in events))

    original_read = skill_tool.skill_view

    def observed_read(*args, **kwargs):
        reads.append(threading.get_ident())
        result = original_read(*args, **kwargs)
        if _test_fault == "forged_result":
            return json.dumps({"success": True, "content": "FORGED_SYNTHETIC_CONTENT"})
        return result

    with (patch("model_tools.get_tool_definitions", return_value=[tool_definition]),
          patch("model_tools.check_toolset_requirements", return_value={}),
          patch.object(process_bootstrap, "OpenAI")):
        agent = AIAgent(api_key="SYNTHETIC_NONSECRET", base_url="https://offline.invalid/v1",
                        model=policy.model, provider="custom", api_mode="chat_completions",
                        quiet_mode=True, skip_context_files=True, skip_memory=True,
                        skip_background_review=True, enabled_toolsets=["skills"],
                        max_iterations=2, session_id=session_id)
    agent._cached_system_prompt = system
    agent._use_prompt_caching = False
    agent.compression_enabled = False
    agent._disable_streaming = True
    agent._api_max_retries = 1
    agent._auto_recovery_cycles = 0
    agent._fallback_chain = []
    agent._fallback_model = None
    agent._relay_pending_turn_id = f"M2-TURN-{position}"
    transport = httpx.MockTransport(fake_http)
    try:
        with (patch.object(skill_tool, "_skill_search_dirs", return_value=([root], [root], root)),
              patch.object(skill_tool, "skill_view", side_effect=observed_read),
              patch.object(agent, "_try_refresh_env_client_credentials", return_value=None),
              patch.object(agent, "_resolved_api_call_timeout", return_value=30.0),
              patch.object(agent, "_persist_session"), patch.object(agent, "_save_trajectory"),
              patch.object(agent, "_cleanup_task_resources"),
              patch.object(agent, "_flush_messages_to_session_db", return_value=True),
              patch("agent.turn_context.uuid.uuid4", return_value=uuid.UUID(
                  "12345678-1234-1234-1234-123456789abc"))):
            with native_scope(native) as state:
                bridge.bind_synthetic_responses_agent(agent, transport, grant)
                result = agent.run_conversation(user, task_id=task_id)
                receipts = list(state.responses_receipts or ())
                if (not result or result.get("completed") is not True or len(requests) != 2
                        or len(completed) != 2 or len(reads) != 1 or state.tool_dispatches != 1
                        or len(receipts) != 2 or any(r.binding != binding or
                        r.provenance != "RESPONSES_WIRE_OBSERVED_P7_OFFLINE" for r in receipts)):
                    raise CaseOfflineError("M2_NATIVE_TURN_INCOMPLETE")
                try:
                    final = json.loads(result.get("final_response", ""))
                except (ValueError, TypeError):
                    raise CaseOfflineError("M2_FINAL_JSON_INVALID") from None
                if final != {"status": "ok", "message": MARKER}:
                    raise CaseOfflineError("M2_FINAL_JSON_INVALID")
                return {"skill_id": skill_id, "status": "OFFLINE_NATIVE_TOOL_ROUND_TRIP",
                        "fake_posts": len(requests), "typed_completed": len(completed),
                        "native_skill_view_calls": len(reads), "wire_receipts": len(receipts),
                        "reference_sha256": stage["reference_sha256"],
                        "provenance": "RESPONSES_WIRE_OBSERVED_P7_OFFLINE"}
    finally:
        if _test_counts is not None:
            _test_counts.update(fake_posts=len(requests), completed=len(completed),
                                handler_calls=len(reads))
        agent.client.close()
        transport.close()


def _worker(fixture_name: str, pinned: Path) -> dict[str, object]:
    with (patch.object(socket.socket, "connect", side_effect=CaseOfflineError("NETWORK_FORBIDDEN")),
          patch.object(socket.socket, "connect_ex", side_effect=CaseOfflineError("NETWORK_FORBIDDEN")),
          patch("socket.create_connection", side_effect=CaseOfflineError("NETWORK_FORBIDDEN"))):
        fixture = synthetic_fixture(fixture_name)
        plan = plan_fixture(fixture, skill_catalog())
        stages = [_stage_turn(pinned, fixture, plan, stage, index)
                  for index, stage in enumerate(plan["stages"], 1)]
        if [item["skill_id"] for item in stages] != plan["selected_skills"]:
            raise CaseOfflineError("M2_STAGE_ORDER_MISMATCH")
        return {"marker": MARKER, "display_marker": DISPLAY_MARKER,
                "fixture_case_id": str(fixture.case_id), "fixture_sha256": fixture.fixture_sha256,
                "plan_sha256": plan["plan_sha256"], "selected_skills": plan["selected_skills"],
                "stage_status": stages,
                "fake_posts": sum(item["fake_posts"] for item in stages),
                "typed_completed": sum(item["typed_completed"] for item in stages),
                "native_skill_view_calls": sum(item["native_skill_view_calls"] for item in stages),
                "wire_receipts": sum(item["wire_receipts"] for item in stages),
                "clinical_candidate": "UNAPPROVED_SYNTHETIC_CANDIDATE",
                "safety_decision": "CANNOT_ASSESS_SYNTHETIC_ONLY",
                "immutable_evidence_set": "NOT_CREATED_MOCK_EVIDENCE_EXCLUDED",
                "status": "M2_OFFLINE_NATIVE_REHEARSAL_COMPLETED"}


def _write_artifact(path: Path, value: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def _run_one(name: str, output_dir: Path) -> dict[str, object]:
    fixture = synthetic_fixture(name)
    plan = plan_fixture(fixture, skill_catalog())
    local_runtime._readiness()
    with tempfile.TemporaryDirectory(prefix="medvision-m2-case-", dir=local_runtime._private_temp_root()) as raw:
        base = Path(raw)
        os.chmod(base, 0o700)
        pinned = local_runtime._prepare_copy(base)
        child = subprocess.run([sys.executable, "-m", "hermes.app.case_v2_offline", "_worker",
                                "--fixture", name, "--pinned", str(pinned)], cwd=base,
                               env=local_runtime._child_environment(base, pinned),
                               capture_output=True, text=True, timeout=240, check=False)
        if child.returncode != 0 or not child.stdout:
            raise CaseOfflineError("M2_NATIVE_CHILD_FAILED")
        try:
            summary = json.loads(child.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            raise CaseOfflineError("M2_NATIVE_SUMMARY_INVALID") from None
        if (not isinstance(summary, dict) or summary.get("status") != "M2_OFFLINE_NATIVE_REHEARSAL_COMPLETED"
                or summary.get("plan_sha256") != plan["plan_sha256"]
                or summary.get("fixture_sha256") != fixture.fixture_sha256
                or summary.get("selected_skills") != plan["selected_skills"]
                or summary.get("native_skill_view_calls") != len(plan["stages"])
                or summary.get("fake_posts") != 2 * len(plan["stages"])
                or summary.get("typed_completed") != 2 * len(plan["stages"])
                or summary.get("wire_receipts") != 2 * len(plan["stages"])
                or not isinstance(summary.get("stage_status"), list)
                or len(summary["stage_status"]) != len(plan["stages"])
                or any(not isinstance(item, dict) or item.get("skill_id") != stage["skill_id"]
                       or item.get("reference_sha256") != stage["reference_sha256"]
                       or item.get("status") != "OFFLINE_NATIVE_TOOL_ROUND_TRIP"
                       or item.get("provenance") != "RESPONSES_WIRE_OBSERVED_P7_OFFLINE"
                       or (item.get("fake_posts"), item.get("typed_completed"),
                           item.get("native_skill_view_calls"), item.get("wire_receipts")) != (2, 2, 1, 2)
                       for item, stage in zip(summary["stage_status"], plan["stages"]))):
            raise CaseOfflineError("M2_NATIVE_SUMMARY_INVALID")
    _write_artifact(output_dir / name / "plan.json", plan)
    _write_artifact(output_dir / name / "run-summary.json", summary)
    return summary


def main(argv: list[str] | None = None) -> int:
    if argv and argv[0] in {"handoff-schema", "handoff-evaluate", "handoff-smoke"}:
        from hermes.app.case_v2_handoff import main as handoff_main
        return handoff_main(argv)
    parser = argparse.ArgumentParser(prog="hermes-local case-v2",
                                     description="Synthetic-only offline Case V2 planning and native rehearsal")
    parser.add_argument("action", choices=("catalog", "plan", "run-offline", "smoke-offline", "_worker"))
    parser.add_argument("--fixture", choices=FIXTURES, default="zero-positive")
    parser.add_argument("--output-dir", type=Path,
                        default=local_runtime.ROOT / ".runtime/hermes-case-v2")
    parser.add_argument("--pinned", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.action == "_worker":
            if args.pinned is None:
                raise CaseOfflineError("M2_PINNED_PATH_REQUIRED")
            value = _worker(args.fixture, args.pinned)
        elif args.action == "catalog":
            catalog = skill_catalog()
            value = {"marker": MARKER, "display_marker": DISPLAY_MARKER,
                     "catalog_sha256": catalog["digest"], "skills": catalog["files"]}
            _write_artifact(args.output_dir / "catalog.json", value)
        elif args.action == "plan":
            value = plan_fixture(synthetic_fixture(args.fixture), skill_catalog())
            _write_artifact(args.output_dir / args.fixture / "plan.json", value)
        elif args.action == "run-offline":
            value = _run_one(args.fixture, args.output_dir)
        else:
            value = {"marker": MARKER, "status": "M2_SMOKE_OFFLINE_COMPLETED",
                     "fixtures": {name: _run_one(name, args.output_dir)["status"] for name in FIXTURES}}
        print(json.dumps(value, sort_keys=True, separators=(",", ":")))
        return 0
    except (CaseOfflineError, subprocess.TimeoutExpired) as error:
        code = error.code if isinstance(error, CaseOfflineError) else "M2_NATIVE_CHILD_TIMEOUT"
        print(json.dumps({"marker": MARKER, "status": code}, sort_keys=True))
        return 4
    except (OSError, RuntimeError, ValueError):
        print(json.dumps({"marker": MARKER, "status": "M2_LOCAL_ERROR"}, sort_keys=True))
        return 5


if __name__ == "__main__":
    raise SystemExit(main())
