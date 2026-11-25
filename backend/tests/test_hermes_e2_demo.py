"""The school demo must not turn a patient study into a live Plus request."""

import asyncio
import json
import os
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings
from app.core.errors import DomainError
from app.integrations.canonical_v1 import CANONICAL_CLASSES
from app.modules.hermes import demo_routes


def test_demo_workup_migration_on_disposable_database(test_database_url):
    async def check():
        engine = create_async_engine(test_database_url)
        try:
            async with engine.connect() as connection:
                rows = await connection.execute(text(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema='public' AND table_name IN "
                    "('hermes_demo_workups','hermes_demo_requests') ORDER BY table_name"
                ))
                assert [row[0] for row in rows] == ["hermes_demo_requests", "hermes_demo_workups"]
        finally:
            await engine.dispose()

    asyncio.run(check())


def sample_payload():
    return {
        "kind": "SYNTHETIC_E2_DEMO", "marker": "SYNTHETIC_E2_DEMO_ONLY",
        "model_version": demo_routes.E2_VERSION,
        "checkpoint_sha256": demo_routes.E2_CHECKPOINT,
        "findings": [
            {"class_id": index, "name": name, "score": 0.9 if index == 3 else 0.1,
             "threshold": 0.5, "decision": "POSITIVE" if index == 3 else "NEGATIVE"}
            for index, name in enumerate(CANONICAL_CLASSES)
        ],
    }


def test_demo_proposal_rejects_unapproved_test_or_reason():
    payload = sample_payload()
    payload["findings"][6].update(score=0.51, decision="POSITIVE")
    candidates = [{"code": code, "label": demo_routes.WORKUP_LABELS[code],
                   "reason": demo_routes.WORKUP_REASONS[code]}
                  for code in sorted(demo_routes.WORKUP_CODES)]
    proposal = {"profile": "EDUCATIONAL_RULE_BASED_V1", "uncertainty": "REVIEW_REQUIRED",
                "near_threshold_class_ids": [6], "nonspecific_positive_class_ids": [6],
                "candidates": candidates, "clinical_use_allowed": False}
    assert demo_routes._proposal(proposal, payload) == proposal
    candidates[0]["reason"] = "Bắt buộc xét nghiệm"
    with pytest.raises(DomainError):
        demo_routes._proposal(proposal, payload)
    candidates[0]["code"] = []
    with pytest.raises(DomainError):
        demo_routes._proposal(proposal, payload)


def test_demo_payload_requires_pinned_generated_study_and_strips_identifiers(monkeypatch):
    study_id = uuid4()
    monkeypatch.setattr(settings, "APP_ENV", "development")
    monkeypatch.setattr(settings, "HERMES_DEMO_STUDY_ID", str(study_id))
    monkeypatch.setattr(settings, "HERMES_DEMO_BASE_URL", "http://host.docker.internal:18762")
    monkeypatch.setattr(settings, "HERMES_DEMO_TOKEN_FILE", "/tmp/test-only")
    actor = SimpleNamespace(roles=["DOCTOR"])
    study = SimpleNamespace(id=study_id, patient_id=uuid4(),
                            description="SYNTHETIC E2 WEB TEST test — NOT FOR CLINICAL USE")
    patient = SimpleNamespace(code="DEMO-P001", full_name="Demo Patient 1")
    ai = SimpleNamespace(id=uuid4(), is_mock=False, model_version_id=uuid4(),
                         provenance={"provider": "real", "checkpoint_sha256": demo_routes.E2_CHECKPOINT,
                                     "ordered_labels": list(CANONICAL_CLASSES)})
    model = SimpleNamespace(version=demo_routes.E2_VERSION, is_mock=False)
    image_id = uuid4()
    findings = [SimpleNamespace(label=name, probability=0.9 if index == 3 else 0.1,
                                threshold=0.5, positive=index == 3, instance_id=image_id)
                for index, name in enumerate(CANONICAL_CLASSES)]

    async def accessible(_db, _id, _actor):
        return study

    class FakeDb:
        scalar_calls = 0

        async def get(self, cls, _id):
            return patient if cls.__name__ == "Patient" else model

        async def scalar(self, _query):
            return ai

        async def scalars(self, _query):
            self.scalar_calls += 1
            return findings if self.scalar_calls == 1 else [SimpleNamespace(id=image_id)]

    monkeypatch.setattr(demo_routes, "accessible_study", accessible)
    payload = asyncio.run(demo_routes._demo_payload(study_id, FakeDb(), actor))
    assert payload == sample_payload()
    rendered = json.dumps(payload)
    assert all(word not in rendered for word in ("Demo Patient 1", "DEMO-P001", str(study_id),
                                                  "description", "clinical", "DICOM"))
    patient.code = "REAL-PATIENT"
    with pytest.raises(DomainError):
        asyncio.run(demo_routes._demo_payload(study_id, FakeDb(), actor))
    patient.code = "DEMO-P001"
    with pytest.raises(DomainError):
        asyncio.run(demo_routes._demo_payload(uuid4(), FakeDb(), actor))


def test_backend_accepts_only_guarded_two_post_result(monkeypatch, tmp_path):
    study_id = uuid4()
    key = uuid4()
    payload = sample_payload()
    token_file = tmp_path / "channel"
    token_file.write_text("a" * 64 + "\n")
    os.chmod(token_file, 0o600)
    monkeypatch.setattr(settings, "HERMES_DEMO_BASE_URL", "http://host.docker.internal:18762")
    monkeypatch.setattr(settings, "HERMES_DEMO_TOKEN_FILE", str(token_file))

    async def source(*_args):
        return payload

    monkeypatch.setattr(demo_routes, "_demo_payload", source)
    sent = []
    native_client = httpx.AsyncClient

    def handler(request):
        sent.append(request)
        body = json.loads(request.content)
        assert body == payload
        assert request.headers["Authorization"] == "Bearer " + "a" * 64
        assert request.headers["Idempotency-Key"] == str(key)
        return httpx.Response(200, json={
            "status": "VERIFIED", "code": "LIVE_SYNTHETIC_HERMES_TOOL_ROUND_TRIP_VERIFIED",
            "display_marker": demo_routes.MARKER, "clinical_use_allowed": False,
            "input_sha256": demo_routes.hashlib.sha256(request.content).hexdigest(),
            "message": "Synthetic E2 findings only", "model": "gpt-6.1-sol",
            "responses_posts": 2, "completed_events": 2,
            "native_skill_view_calls": 1, "wire_guard_receipts": 2,
            "round_number": 1,
            "workup_proposal": {"profile": "EDUCATIONAL_RULE_BASED_V1",
                                "uncertainty": "NO_WORKUP_TRIGGER",
                                "near_threshold_class_ids": [],
                                "nonspecific_positive_class_ids": [],
                                "candidates": [],
                                "clinical_use_allowed": False},
        })

    def fake_client(*args, **kwargs):
        return native_client(transport=httpx.MockTransport(handler), trust_env=False)

    monkeypatch.setattr(demo_routes.httpx, "AsyncClient", fake_client)
    result = asyncio.run(demo_routes.run_demo(study_id, demo_routes.RunInput(idempotency_key=key), None, None))
    assert result["status"] == "VERIFIED"
    assert result["message"] == "Synthetic E2 findings only"
    assert len(sent) == 1


def test_workup_requires_doctor_selection_and_all_approved_results(monkeypatch):
    study_id = uuid4()
    actor = SimpleNamespace(id=uuid4())
    payload = sample_payload()
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    row = SimpleNamespace(id=uuid4(), status="PROPOSED", uncertainty="REVIEW_REQUIRED",
                          source_sha256=demo_routes.hashlib.sha256(raw).hexdigest(),
                          round1_message="Synthetic first turn", round2_message="")
    requests = [SimpleNamespace(id=uuid4(), code=code, label=code, reason="Demo only",
                                status="CANDIDATE", result_category="")
                for code in ("CBC", "CRP")]

    async def source(*_args):
        return payload

    async def get_workup(*_args, **_kwargs):
        return row

    class FakeDb:
        commits = 0

        async def scalars(self, _query):
            return requests

        async def commit(self):
            self.commits += 1

    db = FakeDb()
    monkeypatch.setattr(demo_routes, "_demo_payload", source)
    monkeypatch.setattr(demo_routes, "_workup", get_workup)
    monkeypatch.setattr(demo_routes, "record", lambda *_args, **_kwargs: None)
    with pytest.raises(DomainError):
        asyncio.run(demo_routes.approve_workup(study_id, demo_routes.ApprovalInput(codes=["CBC", "CBC"]), db, actor))
    approved = asyncio.run(demo_routes.approve_workup(
        study_id, demo_routes.ApprovalInput(codes=["CBC"]), db, actor))
    assert approved["status"] == "APPROVED"
    assert [item.status for item in requests] == ["APPROVED", "DECLINED"]
    with pytest.raises(DomainError):
        asyncio.run(demo_routes.record_demo_result(
            study_id, demo_routes.ResultInput(code="CRP", result="NORMAL"), db, actor))
    recorded = asyncio.run(demo_routes.record_demo_result(
        study_id, demo_routes.ResultInput(code="CBC", result="INCONCLUSIVE"), db, actor))
    assert recorded["status"] == "RESULTS_READY"
    with pytest.raises(DomainError):
        asyncio.run(demo_routes.record_demo_result(
            study_id, demo_routes.ResultInput(code="CBC", result="NORMAL"), db, actor))

    sent = []

    async def fake_send(second, _key, *, round_number):
        sent.append(second)
        assert round_number == 2
        return {"status": "VERIFIED", "message": "Synthetic second turn",
                "input_sha256": "a" * 64}

    monkeypatch.setattr(demo_routes, "_send_demo", fake_send)
    final = asyncio.run(demo_routes.reassess_workup(
        study_id, demo_routes.RunInput(idempotency_key=uuid4()), db, actor))
    assert final["status"] == "VERIFIED"
    assert row.status == "REASSESSED"
    assert sent[0]["workup_results"] == [{"code": "CBC", "result": "INCONCLUSIVE"}]
    assert sent[0]["prior_input_sha256"] == row.source_sha256
    with pytest.raises(DomainError):
        asyncio.run(demo_routes.reassess_workup(
            study_id, demo_routes.RunInput(idempotency_key=uuid4()), db, actor))
    assert db.commits == 3
