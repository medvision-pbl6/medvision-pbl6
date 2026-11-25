"""Round 2 PostgreSQL Concurrency Torture, Deadlock Freedom, HTTP Lock Release & Schema Parity Suite."""

from __future__ import annotations

import asyncio
import os
import subprocess
from collections.abc import AsyncIterator
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.session import get_db
from app.integrations.canonical_v1 import CANONICAL_CLASSES
from app.main import app
from app.modules.ai_results.models import (
    AIFinding,
    AIJob,
    AIResult,
    AIRun,
    ModelVersion,
    ThresholdVersion,
)
from app.modules.auth.models import User
from app.modules.doctor_review.models import DoctorReview
from app.modules.hermes import demo_routes
from app.modules.hermes.models import HermesDemoWorkup, HermesRun
from app.modules.hospital.models import Bed, Encounter
from app.modules.studies.models import Study
from app.workers.tasks import process_hermes
from tests.conftest import login
from tests.test_imaging import synthetic_dicom


async def _gather_asgi_requests(
    test_database_url: str,
    requests_spec: list[tuple[str, str, dict[str, str], dict[str, Any] | None]],
) -> list[httpx.Response]:
    """Execute genuinely concurrent ASGI HTTP requests over independent AsyncSessions against PostgreSQL."""
    eng = create_async_engine(
        test_database_url,
        poolclass=NullPool,
        connect_args={"options": "-c lock_timeout=10000 -c idle_in_transaction_session_timeout=60000"},
    )
    sessions = async_sessionmaker(eng, expire_on_commit=False)
    previous_override = app.dependency_overrides.get(get_db)

    async def _loop_db() -> AsyncIterator[AsyncSession]:
        async with sessions() as db:
            yield db

    app.dependency_overrides[get_db] = _loop_db
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as async_client:
            barrier = asyncio.Barrier(len(requests_spec))

            async def _fire(idx: int, method: str, path: str, headers: dict[str, str], body: dict[str, Any] | None) -> httpx.Response:
                await barrier.wait()
                return await async_client.request(
                    method,
                    path,
                    headers={**headers, "X-Forwarded-For": f"10.99.{idx // 250}.{(idx % 250) + 1}"},
                    json=body,
                )

            return list(
                await asyncio.gather(
                    *(_fire(i, m, p, h, b) for i, (m, p, h, b) in enumerate(requests_spec))
                )
            )
    finally:
        if previous_override is not None:
            app.dependency_overrides[get_db] = previous_override
        else:
            app.dependency_overrides.pop(get_db, None)
        await eng.dispose()


def test_r2_10_concurrent_duplicate_cccd_and_mixed_case_bhyt_registrations(
    client: TestClient,
    test_database_url: str,
) -> None:
    staff = login(client, "staff")
    receptionist = login(client, "receptionist")

    # 1. 10 concurrent POST /api/v1/patients with identical 12-digit CCCD -> 1x 201, 9x 409, 0x 500
    shared_cccd = "048202777999"
    cccd_specs = [
        (
            "POST",
            "/api/v1/patients",
            staff,
            {
                "full_name": f"Concurrent CCCD {idx}",
                "date_of_birth": "1992-05-10",
                "sex": "MALE",
                "phone": "0905123456",
                "citizen_id": shared_cccd,
            },
        )
        for idx in range(10)
    ]
    cccd_responses = asyncio.run(_gather_asgi_requests(test_database_url, cccd_specs))
    cccd_codes = [r.status_code for r in cccd_responses]
    assert 500 not in cccd_codes, [r.text for r in cccd_responses]
    assert cccd_codes.count(201) == 1, cccd_codes
    assert cccd_codes.count(409) == 9, cccd_codes

    # 2. 10 concurrent POST /api/v1/reception/patients with mixed lowercase/uppercase BHYT -> 1x 201, 9x 409, 0x 500
    bhyt_specs = [
        (
            "POST",
            "/api/v1/reception/patients",
            receptionist,
            {
                "full_name": f"Concurrent BHYT {idx}",
                "date_of_birth": "1994-07-20",
                "sex": "FEMALE",
                "phone": "0912345678",
                "insurance_number": "dn4482027779991" if idx % 2 == 0 else "DN4482027779991",
            },
        )
        for idx in range(10)
    ]
    bhyt_responses = asyncio.run(_gather_asgi_requests(test_database_url, bhyt_specs))
    bhyt_codes = [r.status_code for r in bhyt_responses]
    assert 500 not in bhyt_codes, [r.text for r in bhyt_responses]
    assert bhyt_codes.count(201) == 1, bhyt_codes
    assert bhyt_codes.count(409) == 9, bhyt_codes


def test_r2_10_concurrent_reception_checkins_never_create_duplicate_active_encounters(
    client: TestClient,
    test_database_url: str,
) -> None:
    sfx = uuid4().hex[:6].upper()
    admin = login(client, "admin")
    receptionist = login(client, "receptionist")

    floor = client.post(
        "/api/v1/admin/floors", headers=admin, json={"code": f"CF-{sfx}", "name": "Tầng C", "sort_order": 1}
    ).json()
    clinic = client.post(
        "/api/v1/admin/departments",
        headers=admin,
        json={"code": f"CC-{sfx}", "name_vi": "Khoa Nội C", "kind": "CLINICAL"},
    ).json()
    room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={
            "department_id": clinic["id"],
            "floor_id": floor["id"],
            "code": f"CR-{sfx}",
            "name": "Phòng Khám C",
            "room_type": "CONSULTATION",
        },
    ).json()
    reg = client.post(
        "/api/v1/reception/patients",
        headers=receptionist,
        json={
            "full_name": "Nguyễn Chống Trùng Lượt Khám",
            "date_of_birth": "1986-03-15",
            "sex": "MALE",
            "phone": "0905888111",
        },
    ).json()["patient"]

    specs = [
        (
            "POST",
            "/api/v1/reception/check-in",
            receptionist,
            {
                "patient_id": reg["id"],
                "reason_for_visit": f"Đau ngực đồng thời #{idx}",
                "initial_symptoms": "Khó thở",
                "priority": "URGENT",
                "department_id": clinic["id"],
                "room_id": room["id"],
            },
        )
        for idx in range(10)
    ]
    responses = asyncio.run(_gather_asgi_requests(test_database_url, specs))
    codes = [r.status_code for r in responses]
    assert 500 not in codes, [r.text for r in responses]
    assert codes.count(201) == 1, f"Expected 1x 201 and 9x 409, got {codes}"
    assert codes.count(409) == 9, f"Expected 9x 409, got {codes}"

    async def _count_active_encounters() -> int:
        eng = create_async_engine(test_database_url, poolclass=NullPool)
        sessions = async_sessionmaker(eng, expire_on_commit=False)
        async with sessions() as db:
            cnt = int(
                await db.scalar(
                    select(func.count())
                    .select_from(Encounter)
                    .where(Encounter.patient_id == UUID(reg["id"]), Encounter.status != "COMPLETED")
                )
                or 0
            )
        await eng.dispose()
        return cnt

    assert asyncio.run(_count_active_encounters()) == 1


def test_r2_parallel_hermes_worker_report_release_bed_races_and_demo_http_lock_release(
    client: TestClient,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sfx = uuid4().hex[:6].upper()
    admin = login(client, "admin")
    staff = login(client, "staff")
    doctor = login(client, "doctor")
    receptionist = login(client, "receptionist")
    inpatient_staff = login(client, "inpatient_staff")

    # --- SUBTEST A: PR #8 demo_routes.run_demo & reassess_workup MUST NOT hold DB row locks during _send_demo HTTP I/O ---
    p1 = next(
        row
        for row in client.get("/api/v1/patients?q=DEMO-P001", headers=staff).json()["items"]
        if row["code"] == "DEMO-P001"
    )
    demo_study = client.post(
        "/api/v1/studies",
        headers=staff,
        json={"patient_id": p1["id"], "description": f"SYNTHETIC E2 WEB TEST {sfx}"},
    ).json()
    demo_study_id = UUID(demo_study["id"])
    uploaded_inst = client.post(
        f"/api/v1/studies/{demo_study_id}/dicom",
        headers={**staff, "Content-Type": "application/dicom"},
        content=synthetic_dicom(),
    )
    assert uploaded_inst.status_code == 201, uploaded_inst.text
    inst_id = UUID(uploaded_inst.json()["id"])
    assert client.post(f"/api/v1/studies/{demo_study_id}/ingest", headers=staff).status_code == 200

    async def _seed_e2_demo_study() -> None:
        eng = create_async_engine(test_database_url, poolclass=NullPool)
        sessions = async_sessionmaker(eng, expire_on_commit=False)
        async with sessions() as db:
            st = await db.get(Study, demo_study_id)
            assert st is not None
            st.status = "AI_COMPLETED"
            mv = await db.scalar(select(ModelVersion).where(ModelVersion.version == demo_routes.E2_VERSION))
            if mv is None:
                mv = ModelVersion(name="densenet121-e2", version=demo_routes.E2_VERSION, preprocessing_version="v4", is_mock=False)
                db.add(mv)
            tv = await db.scalar(select(ThresholdVersion).where(ThresholdVersion.version == "e2-v4"))
            if tv is None:
                tv = ThresholdVersion(version="e2-v4")
                db.add(tv)
            await db.flush()
            job = AIJob(study_id=st.id, requested_by=st.created_by, status="COMPLETED", idempotency_key=f"e2-demo-{sfx}")
            db.add(job)
            await db.flush()
            airun = AIRun(job_id=job.id, attempt=1, adapter="http", status="COMPLETED")
            db.add(airun)
            await db.flush()
            aires = AIResult(
                study_id=st.id,
                run_id=airun.id,
                model_version_id=mv.id,
                threshold_version_id=tv.id,
                preprocessing_version="v4",
                summary="E2 synthetic",
                is_mock=False,
                provenance={
                    "provider": "real",
                    "checkpoint_sha256": demo_routes.E2_CHECKPOINT,
                    "ordered_labels": list(CANONICAL_CLASSES),
                },
            )
            db.add(aires)
            await db.flush()
            for idx, label in enumerate(CANONICAL_CLASSES):
                prob = 0.65 if label == "Infiltration" else 0.10
                thresh = 0.50
                db.add(
                    AIFinding(
                        result_id=aires.id,
                        instance_id=inst_id,
                        label=label,
                        probability=prob,
                        threshold=thresh,
                        positive=(prob >= thresh),
                        description=f"class {idx}",
                    )
                )
            await db.commit()
        await eng.dispose()

    asyncio.run(_seed_e2_demo_study())
    monkeypatch.setattr(settings, "HERMES_DEMO_STUDY_ID", str(demo_study_id))
    monkeypatch.setattr(settings, "HERMES_DEMO_BASE_URL", "http://127.0.0.1:18762")
    monkeypatch.setattr(settings, "HERMES_DEMO_TOKEN_FILE", "/tmp/fake-token")

    study_unlocked_in_round1 = False
    workup_unlocked_in_round2 = False

    async def _probing_send_demo(payload: dict[str, Any], key: UUID, *, round_number: int) -> dict[str, Any]:
        nonlocal study_unlocked_in_round1, workup_unlocked_in_round2
        probe_eng = create_async_engine(test_database_url, poolclass=NullPool)
        probe_sessions = async_sessionmaker(probe_eng, expire_on_commit=False)
        async with probe_sessions() as probe_db:
            if round_number == 1:
                got_study = await probe_db.scalar(
                    select(Study.id).where(Study.id == demo_study_id).with_for_update(skip_locked=True)
                )
                study_unlocked_in_round1 = got_study is not None
            else:
                got_workup = await probe_db.scalar(
                    select(HermesDemoWorkup.id)
                    .where(HermesDemoWorkup.study_id == demo_study_id)
                    .with_for_update(skip_locked=True)
                )
                workup_unlocked_in_round2 = got_workup is not None
        await probe_eng.dispose()
        import hashlib
        import json

        raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()
        proposal = (
            {
                "profile": "EDUCATIONAL_RULE_BASED_V1",
                "uncertainty": "REVIEW_REQUIRED",
                "near_threshold_class_ids": [],
                "nonspecific_positive_class_ids": [CANONICAL_CLASSES.index("Infiltration")],
                "candidates": [
                    {"code": c, "label": demo_routes.WORKUP_LABELS[c], "reason": demo_routes.WORKUP_REASONS[c]}
                    for c in sorted(demo_routes.WORKUP_CODES)
                ],
                "clinical_use_allowed": False,
            }
            if round_number == 1
            else None
        )
        return {
            "status": "VERIFIED",
            "code": "LIVE_SYNTHETIC_HERMES_TOOL_ROUND_TRIP_VERIFIED",
            "message": f"Synthetic round {round_number} message",
            "display_marker": demo_routes.MARKER,
            "model": "gpt-6.1-sol",
            "input_sha256": digest,
            "responses_posts": 2,
            "completed_events": 2,
            "native_skill_view_calls": 1,
            "wire_guard_receipts": 2,
            "round_number": round_number,
            "workup_proposal": proposal,
            "clinical_use_allowed": False,
        }

    monkeypatch.setattr(demo_routes, "_send_demo", _probing_send_demo)

    r1_demo = client.post(
        f"/api/v1/studies/{demo_study_id}/hermes-demo",
        headers=doctor,
        json={"idempotency_key": str(uuid4())},
    )
    assert r1_demo.status_code == 200, r1_demo.text
    assert study_unlocked_in_round1 is True, "Study row lock was held across external _send_demo HTTP call!"

    assert (
        client.post(
            f"/api/v1/studies/{demo_study_id}/hermes-demo/workup/approve",
            headers=doctor,
            json={"codes": ["CBC"]},
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/studies/{demo_study_id}/hermes-demo/workup/results",
            headers=doctor,
            json={"code": "CBC", "result": "ABNORMAL"},
        ).status_code
        == 200
    )
    r2_demo = client.post(
        f"/api/v1/studies/{demo_study_id}/hermes-demo/workup/reassess",
        headers=doctor,
        json={"idempotency_key": str(uuid4())},
    )
    assert r2_demo.status_code == 200, r2_demo.text
    assert workup_unlocked_in_round2 is True, "HermesDemoWorkup row lock was held across external _send_demo HTTP call!"

    # --- SUBTEST B: Concurrent Doctor review-without-hermes vs Worker process_hermes(db) ---
    race_study = client.post(
        "/api/v1/studies",
        headers=staff,
        json={"patient_id": p1["id"], "description": f"Hermes race {sfx}"},
    ).json()
    race_study_id = UUID(race_study["id"])

    async def _seed_hermes_race_and_execute() -> tuple[int, str, str]:
        eng = create_async_engine(test_database_url, poolclass=NullPool)
        sessions = async_sessionmaker(eng, expire_on_commit=False)
        async with sessions() as db:
            st = await db.get(Study, race_study_id)
            assert st is not None
            st.status = "HERMES_PROCESSING"
            mv = await db.scalar(select(ModelVersion).where(ModelVersion.is_mock.is_(True)))
            if mv is None:
                mv = ModelVersion(name="mock", version="1.0", preprocessing_version="v1", is_mock=True)
                db.add(mv)
            tv = await db.scalar(select(ThresholdVersion).limit(1))
            assert tv is not None
            await db.flush()
            job = AIJob(study_id=st.id, requested_by=st.created_by, status="COMPLETED", idempotency_key=f"hrace-{sfx}")
            db.add(job)
            await db.flush()
            ar = AIRun(job_id=job.id, attempt=1, adapter="mock", status="COMPLETED")
            db.add(ar)
            await db.flush()
            aires = AIResult(
                study_id=st.id,
                run_id=ar.id,
                model_version_id=mv.id,
                threshold_version_id=tv.id,
                preprocessing_version="v1",
                summary="Mock",
                is_mock=True,
                provenance={"provider": "mock"},
            )
            db.add(aires)
            await db.flush()
            db.add(HermesRun(study_id=st.id, ai_result_id=aires.id, adapter="mock", status="QUEUED"))
            await db.commit()

        prev = app.dependency_overrides.get(get_db)

        async def _loop_db() -> AsyncIterator[AsyncSession]:
            async with sessions() as s:
                yield s

        app.dependency_overrides[get_db] = _loop_db
        try:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as ac:
                async def _doctor_bypass() -> httpx.Response:
                    return await ac.post(f"/api/v1/studies/{race_study_id}/review-without-hermes", headers=doctor)

                async def _worker_run() -> bool:
                    async with sessions() as wdb:
                        return await process_hermes(wdb)

                bypass_resp, _ = await asyncio.gather(_doctor_bypass(), _worker_run())

            async with sessions() as check_db:
                final_st = await check_db.get(Study, race_study_id)
                final_hr = await check_db.scalar(select(HermesRun).where(HermesRun.study_id == race_study_id))
                assert final_st is not None and final_hr is not None
                return bypass_resp.status_code, final_st.status, final_hr.status
        finally:
            if prev is not None:
                app.dependency_overrides[get_db] = prev
            else:
                app.dependency_overrides.pop(get_db, None)
            await eng.dispose()

    bypass_code, final_st_status, final_hr_status = asyncio.run(_seed_hermes_race_and_execute())
    assert bypass_code in {200, 409}
    assert final_st_status in {"READY_FOR_REVIEW", "NEED_MORE_DATA"}
    assert final_hr_status in {"SKIPPED", "COMPLETED"}

    # --- SUBTEST C & D: Parallel Report Release + Lab Result on Same Encounter & Parallel Bed Assignment + Cross-Transfer ---
    floor = client.post(
        "/api/v1/admin/floors", headers=admin, json={"code": f"RF-{sfx}", "name": "Tầng R", "sort_order": 1}
    ).json()
    clinic = client.post(
        "/api/v1/admin/departments", headers=admin, json={"code": f"RC-{sfx}", "name_vi": "Khoa Nội R", "kind": "CLINICAL"}
    ).json()
    diag = client.post(
        "/api/v1/admin/departments", headers=admin, json={"code": f"RD-{sfx}", "name_vi": "Khoa CLS R", "kind": "DIAGNOSTIC"}
    ).json()
    ward = client.post(
        "/api/v1/admin/departments", headers=admin, json={"code": f"RW-{sfx}", "name_vi": "Khoa Nội Trú R", "kind": "INPATIENT"}
    ).json()
    c_room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={"department_id": clinic["id"], "floor_id": floor["id"], "code": f"RCR-{sfx}", "name": "PK R", "room_type": "CONSULTATION"},
    ).json()
    l_room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={"department_id": diag["id"], "floor_id": floor["id"], "code": f"RLR-{sfx}", "name": "XN R", "room_type": "LAB"},
    ).json()
    i_room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={"department_id": diag["id"], "floor_id": floor["id"], "code": f"RIR-{sfx}", "name": "XQ R", "room_type": "IMAGING"},
    ).json()
    w_room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={"department_id": ward["id"], "floor_id": floor["id"], "code": f"RWR-{sfx}", "name": "Buồng R", "room_type": "INPATIENT"},
    ).json()
    l_svc = client.post(
        "/api/v1/admin/services",
        headers=admin,
        json={"code": f"RL-{sfx}", "name_vi": "WBC", "category": "LAB", "default_department_id": diag["id"], "default_room_id": l_room["id"], "price": "80000.00"},
    ).json()
    i_svc = client.post(
        "/api/v1/admin/services",
        headers=admin,
        json={"code": f"RI-{sfx}", "name_vi": "CXR", "category": "IMAGING", "default_department_id": diag["id"], "default_room_id": i_room["id"], "price": "160000.00"},
    ).json()
    bed1 = client.post("/api/v1/admin/beds", headers=admin, json={"room_id": w_room["id"], "code": f"B1-{sfx}"}).json()
    bed2 = client.post("/api/v1/admin/beds", headers=admin, json={"room_id": w_room["id"], "code": f"B2-{sfx}"}).json()
    bed3 = client.post("/api/v1/admin/beds", headers=admin, json={"room_id": w_room["id"], "code": f"B3-{sfx}"}).json()

    lab_email = f"rlab-{sfx.lower()}@example.com"
    client.post(
        "/api/v1/admin/users",
        headers=admin,
        json={"email": lab_email, "display_name": "Race Lab", "password": "Test-only-password-2026!", "roles": ["LAB_STAFF"]},
    )
    lab_tok = client.post(
        "/api/v1/auth/login",
        headers={"Origin": "http://localhost:5173"},
        json={"email": lab_email, "password": "Test-only-password-2026!"},
    ).json()["access_token"]
    lab_headers = {"Authorization": f"Bearer {lab_tok}", "Origin": "http://localhost:5173"}

    img_email = f"rimg-{sfx.lower()}@example.com"
    client.post(
        "/api/v1/admin/users",
        headers=admin,
        json={"email": img_email, "display_name": "Race Img", "password": "Test-only-password-2026!", "roles": ["IMAGING_STAFF"]},
    )
    img_tok = client.post(
        "/api/v1/auth/login",
        headers={"Origin": "http://localhost:5173"},
        json={"email": img_email, "password": "Test-only-password-2026!"},
    ).json()["access_token"]
    img_headers = {"Authorization": f"Bearer {img_tok}", "Origin": "http://localhost:5173"}

    chk = client.post(
        "/api/v1/reception/check-in",
        headers=receptionist,
        json={
            "new_patient": {"full_name": "Lê Đua Song Song", "date_of_birth": "1980-04-04", "sex": "MALE", "phone": "0905222333"},
            "reason_for_visit": "Đau ngực cấp",
            "priority": "EMERGENCY",
            "department_id": clinic["id"],
            "room_id": c_room["id"],
        },
    ).json()
    enc_id = chk["encounter"]["id"]
    client.post(f"/api/v1/queue/rooms/{c_room['id']}/call-next", headers=doctor)
    client.post(f"/api/v1/queue/tickets/{chk['ticket']['id']}/start", headers=doctor)
    ord_r = client.post(
        f"/api/v1/encounters/{enc_id}/orders",
        headers=doctor,
        json={"reason": "Song song", "items": [{"service_id": l_svc["id"]}, {"service_id": i_svc["id"], "priority": "EMERGENCY"}]},
    ).json()
    lab_item_id = ord_r["items"][0]["id"]
    img_item_id = ord_r["items"][1]["id"]
    st_r = client.post(f"/api/v1/diagnostic-items/{img_item_id}/imaging-study", headers=img_headers).json()

    async def _prep_signed_study() -> None:
        eng = create_async_engine(test_database_url, poolclass=NullPool)
        sessions = async_sessionmaker(eng, expire_on_commit=False)
        async with sessions() as db:
            doc_u = await db.scalar(select(User).where(User.email == "doctor@example.com"))
            st_obj = await db.get(Study, UUID(st_r["id"]))
            assert doc_u is not None and st_obj is not None
            st_obj.status = "REVIEWED"
            st_obj.assigned_doctor_id = doc_u.id
            db.add(DoctorReview(study_id=st_obj.id, doctor_id=doc_u.id, status="COMPLETED"))
            await db.commit()
        await eng.dispose()

    asyncio.run(_prep_signed_study())
    draft_v = client.post(f"/api/v1/studies/{st_r['id']}/reports", headers=doctor, json={"content": "Báo cáo XQ song song"}).json()
    signed_v = client.post(
        f"/api/v1/reports/{draft_v['id']}/sign",
        headers=doctor,
        json={"confirmed": True, "revision": draft_v["revision"]},
    ).json()

    # Fire DOCTOR release report + LAB_STAFF complete_result AT THE EXACT SAME INSTANT
    parallel_diag = asyncio.run(
        _gather_asgi_requests(
            test_database_url,
            [
                ("POST", f"/api/v1/reports/{draft_v['id']}/release", doctor, {"confirmed": True, "revision": signed_v["revision"]}),
                ("POST", f"/api/v1/diagnostic-items/{lab_item_id}/result", lab_headers, {"value": "9.5", "unit": "G/L", "flag": "NORMAL"}),
            ],
        )
    )
    assert [r.status_code for r in parallel_diag] == [200, 200], [r.text for r in parallel_diag]
    enc_after = client.get(f"/api/v1/encounters/{enc_id}", headers=doctor).json()
    assert enc_after["status"] == "WAITING_RECONSULTATION"
    reconsult_tickets = [t for t in enc_after["tickets"] if t["queue_kind"] == "RECONSULTATION"]
    assert len(reconsult_tickets) == 1

    # Subtest D: Create 2 admissions in a dedicated consultation room and race 2 INPATIENT_STAFF assigning Bed 1 simultaneously, then cross-transferring!
    c_room_adm = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={"department_id": clinic["id"], "floor_id": floor["id"], "code": f"RCA-{sfx}", "name": "PK Nội Trú R", "room_type": "CONSULTATION"},
    ).json()
    adm_ids: list[str] = []
    for idx in range(2):
        c_in = client.post(
            "/api/v1/reception/check-in",
            headers=receptionist,
            json={
                "new_patient": {
                    "full_name": f"Nội Trú Đua Giường {idx}",
                    "date_of_birth": "1975-06-06",
                    "sex": "FEMALE",
                    "phone": f"090577788{idx}",
                },
                "reason_for_visit": "Nhập viện",
                "department_id": clinic["id"],
                "room_id": c_room_adm["id"],
            },
        ).json()
        client.post(f"/api/v1/queue/rooms/{c_room_adm['id']}/call-next", headers=doctor)
        client.post(f"/api/v1/queue/tickets/{c_in['ticket']['id']}/start", headers=doctor)
        adm = client.post(
            f"/api/v1/encounters/{c_in['encounter']['id']}/admission",
            headers=doctor,
            json={"department_id": ward["id"], "reason": "Theo dõi nội trú"},
        ).json()
        adm_ids.append(adm["id"])

    bed_race = asyncio.run(
        _gather_asgi_requests(
            test_database_url,
            [
                ("POST", f"/api/v1/admissions/{adm_ids[0]}/assign-bed", inpatient_staff, {"bed_id": bed1["id"]}),
                ("POST", f"/api/v1/admissions/{adm_ids[1]}/assign-bed", inpatient_staff, {"bed_id": bed1["id"]}),
            ],
        )
    )
    bed_codes = sorted(r.status_code for r in bed_race)
    assert bed_codes == [200, 409], [r.text for r in bed_race]

    # Assign the second admission to bed2, then fire simultaneous transfers toward bed3 -> 1x 200, 1x 409, 0 deadlocks!
    loser_idx = 0 if bed_race[0].status_code == 409 else 1
    assert (
        client.post(
            f"/api/v1/admissions/{adm_ids[loser_idx]}/assign-bed",
            headers=inpatient_staff,
            json={"bed_id": bed2["id"]},
        ).status_code
        == 200
    )
    transfer_race = asyncio.run(
        _gather_asgi_requests(
            test_database_url,
            [
                ("POST", f"/api/v1/admissions/{adm_ids[0]}/transfer-bed", inpatient_staff, {"bed_id": bed3["id"]}),
                ("POST", f"/api/v1/admissions/{adm_ids[1]}/transfer-bed", inpatient_staff, {"bed_id": bed3["id"]}),
            ],
        )
    )
    assert sorted(r.status_code for r in transfer_race) == [200, 409], [r.text for r in transfer_race]

    async def _verify_bed_invariants() -> list[str]:
        eng = create_async_engine(test_database_url, poolclass=NullPool)
        sessions = async_sessionmaker(eng, expire_on_commit=False)
        async with sessions() as db:
            statuses = [
                b.status
                for b in await db.scalars(
                    select(Bed).where(Bed.id.in_([UUID(bed1["id"]), UUID(bed2["id"]), UUID(bed3["id"])]))
                )
            ]
        await eng.dispose()
        return statuses

    bed_statuses = asyncio.run(_verify_bed_invariants())
    assert sorted(bed_statuses) == ["AVAILABLE", "OCCUPIED", "OCCUPIED"]


def test_r2_zero_unindexed_foreign_keys_and_100_percent_orm_schema_parity(
    test_database_url: str,
) -> None:
    # Verify downgrade -1 -> upgrade head lifecycle works cleanly on the latest migration
    env = {**os.environ, "DATABASE_URL": test_database_url}
    subprocess.run(["alembic", "downgrade", "-1"], env=env, check=True, capture_output=True)
    subprocess.run(["alembic", "upgrade", "head"], env=env, check=True, capture_output=True)

    async def _audit_schema() -> tuple[list[str], list[str]]:
        eng = create_async_engine(test_database_url, poolclass=NullPool)
        async with eng.connect() as conn:
            # 1. Find every ForeignKey column in public schema that is NOT the leading column of any B-tree index
            fk_rows = (
                await conn.execute(
                    text(
                        """
                        SELECT tc.table_name, kcu.column_name
                        FROM information_schema.table_constraints tc
                        JOIN information_schema.key_column_usage kcu
                          ON tc.constraint_name = kcu.constraint_name
                         AND tc.table_schema = kcu.table_schema
                        WHERE tc.constraint_type = 'FOREIGN KEY'
                          AND tc.table_schema = 'public'
                        ORDER BY tc.table_name, kcu.column_name
                        """
                    )
                )
            ).all()

            idx_rows = (
                await conn.execute(
                    text(
                        """
                        SELECT t.relname AS table_name, a.attname AS first_col
                        FROM pg_index ix
                        JOIN pg_class t ON t.oid = ix.indrelid
                        JOIN pg_namespace ns ON ns.oid = t.relnamespace
                        JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = ix.indkey[0]
                        WHERE ns.nspname = 'public'
                        """
                    )
                )
            ).all()
            indexed_pairs = {(tbl, col) for tbl, col in idx_rows}
            unindexed_fks = [f"{tbl}.{col}" for tbl, col in fk_rows if (tbl, col) not in indexed_pairs]

            # 2. Verify 100% table/column/nullability/varchar-length parity between SQLAlchemy Base.metadata and PostgreSQL
            col_rows = (
                await conn.execute(
                    text(
                        """
                        SELECT table_name, column_name, is_nullable, character_maximum_length
                        FROM information_schema.columns
                        WHERE table_schema = 'public'
                        """
                    )
                )
            ).all()
            pg_cols = {(t, c): (n == "YES", mlen) for t, c, n, mlen in col_rows}

            drifts: list[str] = []
            for table_name, table in sorted(Base.metadata.tables.items()):
                for col in table.columns:
                    key = (table_name, col.name)
                    if key not in pg_cols:
                        drifts.append(f"Missing column in DB: {table_name}.{col.name}")
                        continue
                    pg_nullable, pg_maxlen = pg_cols[key]
                    if bool(col.nullable) != pg_nullable:
                        drifts.append(
                            f"Nullability drift on {table_name}.{col.name}: ORM={col.nullable} vs PG={pg_nullable}"
                        )
                    orm_len = getattr(col.type, "length", None)
                    if orm_len is not None and pg_maxlen is not None and orm_len != pg_maxlen:
                        drifts.append(
                            f"Length drift on {table_name}.{col.name}: ORM={orm_len} vs PG={pg_maxlen}"
                        )
        await eng.dispose()
        return unindexed_fks, drifts

    unindexed_fks, orm_drifts = asyncio.run(_audit_schema())
    assert orm_drifts == [], f"ORM vs PostgreSQL schema drift detected: {orm_drifts}"
    assert unindexed_fks == [], f"Unindexed ForeignKey columns detected: {unindexed_fks}"
