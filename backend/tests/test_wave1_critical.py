"""Wave 1 TDD tests for all 7 Critical findings (CRIT-01 .. CRIT-07 + MED-08)."""
import asyncio
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.db.session import engine as app_engine
from app.modules.ai_results.models import (
    AIFinding,
    AIJob,
    AIResult,
    ModelVersion,
    ThresholdVersion,
)
from app.modules.audit.models import AuditLog
from app.modules.auth.models import User
from app.modules.doctor_review.models import DoctorReview
from app.modules.hermes.models import HermesRun
from app.modules.hospital.models import ClinicalDecisionRun
from app.modules.patients.models import Patient
from app.modules.studies.models import Study
from app.workers.tasks import process_ai, process_hermes
from tests.conftest import login
from tests.test_imaging import synthetic_dicom


def _setup_clinical_encounter_with_imaging(client: TestClient) -> dict[str, str]:
    sfx = uuid4().hex[:6].upper()
    admin = login(client, "admin")
    floor = client.post(
        "/api/v1/admin/floors", headers=admin, json={"code": f"W1F-{sfx}", "name": f"Tầng {sfx}", "sort_order": 1}
    ).json()
    clinic = client.post(
        "/api/v1/admin/departments",
        headers=admin,
        json={"code": f"W1C-{sfx}", "name_vi": f"Khoa Nội {sfx}", "name_en": f"Clinic {sfx}", "kind": "CLINICAL"},
    ).json()
    img_dept = client.post(
        "/api/v1/admin/departments",
        headers=admin,
        json={"code": f"W1I-{sfx}", "name_vi": f"Khoa CĐHA {sfx}", "name_en": f"Imaging {sfx}", "kind": "DIAGNOSTIC"},
    ).json()
    clinic_room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={
            "department_id": clinic["id"],
            "floor_id": floor["id"],
            "code": f"W1P-{sfx}",
            "name": f"Phòng khám {sfx}",
            "room_type": "CONSULTATION",
        },
    ).json()
    img_room = client.post(
        "/api/v1/admin/rooms",
        headers=admin,
        json={
            "department_id": img_dept["id"],
            "floor_id": floor["id"],
            "code": f"W1X-{sfx}",
            "name": f"Phòng XQ {sfx}",
            "room_type": "IMAGING",
        },
    ).json()
    xr_service = client.post(
        "/api/v1/admin/services",
        headers=admin,
        json={
            "code": f"W1XR-{sfx}",
            "name_vi": f"X-quang ngực {sfx}",
            "name_en": f"CXR {sfx}",
            "category": "IMAGING",
            "default_department_id": img_dept["id"],
            "default_room_id": img_room["id"],
            "price": "150000.00",
        },
    ).json()

    receptionist = login(client, "receptionist")
    p1 = next(
        row for row in client.get("/api/v1/patients?q=DEMO-P001", headers=receptionist).json()["items"] if row["code"] == "DEMO-P001"
    )
    client.patch(
        f"/api/v1/patients/{p1['id']}",
        headers=receptionist,
        json={
            "full_name": "Demo Patient 1",
            "citizen_id": "048091000111",
            "insurance_number": "DN4480910001112",
            "is_active": True,
        },
    )

    enc = client.post(
        "/api/v1/encounters",
        headers=receptionist,
        json={
            "patient_id": p1["id"],
            "reason_for_visit": "Đau ngực khó thở",
            "initial_notes": "Ghi chú nội bộ ban đầu không lộ cho bệnh nhân",
        },
    ).json()
    intake = client.post(
        f"/api/v1/encounters/{enc['id']}/intake",
        headers=receptionist,
        json={"department_id": clinic["id"], "room_id": clinic_room["id"]},
    ).json()

    doctor = login(client, "doctor")
    client.post(f"/api/v1/queue/rooms/{clinic_room['id']}/call-next", headers=doctor)
    client.post(f"/api/v1/queue/tickets/{intake['ticket']['id']}/start", headers=doctor)
    client.put(
        f"/api/v1/encounters/{enc['id']}/consultation",
        headers=doctor,
        json={
            "initial_symptoms": "Ho khan",
            "physical_examination": "Khám thực thể nội bộ của bác sĩ",
            "initial_notes": "Nhận định lâm sàng mật của bác sĩ",
            "organ_system": "RESPIRATORY",
        },
    )
    return {
        "encounter_id": enc["id"],
        "patient_id": p1["id"],
        "clinic_room_id": clinic_room["id"],
        "img_room_id": img_room["id"],
        "xr_service_id": xr_service["id"],
    }


def test_crit01_patient_cannot_read_unreleased_reports_or_internal_notes(
    client: TestClient, test_database_url: str
) -> None:
    ctx = _setup_clinical_encounter_with_imaging(client)
    doctor = login(client, "doctor")
    imaging_staff = login(client, "imaging_staff")
    patient1 = login(client, "patient1")

    order = client.post(
        f"/api/v1/encounters/{ctx['encounter_id']}/orders",
        headers=doctor,
        json={"reason": "Chụp phổi", "items": [{"service_id": ctx["xr_service_id"], "priority": "URGENT"}]},
    ).json()
    item_id = order["items"][0]["id"]
    study = client.post(f"/api/v1/diagnostic-items/{item_id}/imaging-study", headers=imaging_staff).json()
    study_id = study["id"]

    # Advance study to REVIEWED so doctor can author a DRAFT report and then SIGN (without releasing)
    async def _mark_reviewed() -> None:
        eng = create_async_engine(test_database_url, poolclass=NullPool)
        sessions = async_sessionmaker(eng, expire_on_commit=False)
        async with sessions() as db:
            doc = await db.scalar(select(User).where(User.email == "doctor@example.com"))
            st = await db.get(Study, study_id)
            assert st is not None and doc is not None
            st.status = "REVIEWED"
            st.assigned_doctor_id = doc.id
            db.add(DoctorReview(study_id=st.id, doctor_id=doc.id, status="COMPLETED"))
            await db.commit()
        await eng.dispose()

    asyncio.run(_mark_reviewed())

    draft = client.post(
        f"/api/v1/studies/{study_id}/reports",
        headers=doctor,
        json={"content": "BẢN NHÁP NỘI BỘ CHƯA KÝ: Nghi ngờ tổn thương đỉnh phổi"},
    )
    assert draft.status_code in {200, 201}, draft.text
    version = draft.json()

    # Patient reads own encounter while report is DRAFT -> report_version and internal notes MUST be hidden
    p_view_draft = client.get(f"/api/v1/encounters/{ctx['encounter_id']}", headers=patient1)
    assert p_view_draft.status_code == 200
    body_draft = p_view_draft.json()
    assert body_draft["studies"][0]["report_version"] is None
    assert "BẢN NHÁP NỘI BỘ CHƯA KÝ" not in p_view_draft.text
    assert body_draft["initial_notes"] == ""
    assert body_draft["physical_examination"] == ""

    # Doctor signs report (still NOT released) -> patient still MUST NOT see unreleased signed report
    signed = client.post(
        f"/api/v1/reports/{version['id']}/sign",
        headers=doctor,
        json={"confirmed": True, "revision": version["revision"]},
    )
    assert signed.status_code == 200, signed.text
    signed_version = signed.json()
    p_view_signed = client.get(f"/api/v1/encounters/{ctx['encounter_id']}", headers=patient1)
    assert p_view_signed.json()["studies"][0]["report_version"] is None

    # Doctor releases report -> NOW patient CAN read the released report!
    released = client.post(
        f"/api/v1/reports/{version['id']}/release",
        headers=doctor,
        json={"confirmed": True, "revision": signed_version["revision"]},
    )
    assert released.status_code == 200, released.text
    p_view_released = client.get(f"/api/v1/encounters/{ctx['encounter_id']}", headers=patient1)
    assert p_view_released.json()["studies"][0]["report_version"] is not None
    assert "Nghi ngờ tổn thương đỉnh phổi" in p_view_released.json()["studies"][0]["report_version"]["content"]


def test_crit02_non_clinical_roles_blocked_from_sensitive_phi_and_audit_logged(
    client: TestClient, test_database_url: str
) -> None:
    ctx = _setup_clinical_encounter_with_imaging(client)
    doctor = login(client, "doctor")
    diag_res = client.post(
        f"/api/v1/encounters/{ctx['encounter_id']}/diagnosis",
        headers=doctor,
        json={"code": "B20", "name": "Bệnh HIV giai đoạn lâm sàng", "notes": "Chẩn đoán nhạy cảm"},
    )
    assert diag_res.status_code == 201, diag_res.text

    for non_clinical_role in ("cashier", "pharmacist", "receptionist"):
        headers = login(client, non_clinical_role)
        res = client.get(f"/api/v1/encounters/{ctx['encounter_id']}", headers=headers)
        assert res.status_code == 200, res.text
        data = res.json()
        # Sensitive clinical diagnoses, medical history, physical exam, and raw CCCD/BHYT must NOT be exposed
        assert data["diagnoses"] == []
        assert data["studies"] == []
        assert data["diagnostic_items"] == []
        assert data["medical_history"] == []
        assert data["physical_examination"] == ""
        assert data["initial_notes"] == ""
        assert "citizen_id" not in data["patient"]
        assert "048091000111" not in res.text
        assert "Bệnh HIV" not in res.text

    # Doctor reading encounter detail still gets full clinical data AND writes an AuditLog
    doc_view = client.get(f"/api/v1/encounters/{ctx['encounter_id']}", headers=doctor)
    assert doc_view.status_code == 200
    assert len(doc_view.json()["diagnoses"]) == 1

    async def _count_audit() -> int:
        eng = create_async_engine(test_database_url, poolclass=NullPool)
        sessions = async_sessionmaker(eng, expire_on_commit=False)
        async with sessions() as db:
            rows = list(
                await db.scalars(
                    select(AuditLog).where(
                        AuditLog.resource == "encounter",
                        AuditLog.action == "encounter.view",
                    )
                )
            )
            await eng.dispose()
            return len(rows)

    assert asyncio.run(_count_audit()) >= 1


def test_crit03_patch_patient_preserves_unset_cccd_bhyt_and_emergency_contact(client: TestClient) -> None:
    receptionist = login(client, "receptionist")
    doctor = login(client, "doctor")
    reg = client.post(
        "/api/v1/reception/patients",
        headers=receptionist,
        json={
            "full_name": "Bệnh Nhân Giữ CCCD",
            "date_of_birth": "1989-04-12",
            "sex": "FEMALE",
            "phone": "0905111222",
            "citizen_id": "048189005566",
            "insurance_number": "DN4481890055667",
            "emergency_contact_name": "Trần Văn Thân",
            "emergency_contact_phone": "0905999888",
        },
    )
    assert reg.status_code == 201, reg.text
    patient_id = reg.json()["patient"]["id"]

    # Exact partial PATCH payload sent by PatientDetailPage.tsx
    patched = client.patch(
        f"/api/v1/patients/{patient_id}",
        headers=receptionist,
        json={
            "full_name": "Bệnh Nhân Giữ CCCD Đổi Địa Chỉ",
            "phone": "0905333444",
            "address": "99 Nguyễn Văn Linh, Đà Nẵng",
            "is_active": True,
        },
    )
    assert patched.status_code == 200, patched.text

    fetched = client.get(f"/api/v1/patients/{patient_id}", headers=doctor).json()
    assert fetched["address"] == "99 Nguyễn Văn Linh, Đà Nẵng"
    assert fetched["citizen_id"] == "048189005566"
    assert fetched["insurance_number"] == "DN4481890055667"
    assert fetched["emergency_contact_name"] == "Trần Văn Thân"
    assert fetched["emergency_contact_phone"] == "0905999888"


def test_crit04_emergency_priority_imaging_order_creates_study(client: TestClient) -> None:
    ctx = _setup_clinical_encounter_with_imaging(client)
    doctor = login(client, "doctor")
    imaging_staff = login(client, "imaging_staff")

    order = client.post(
        f"/api/v1/encounters/{ctx['encounter_id']}/orders",
        headers=doctor,
        json={"reason": "Tràn khí màng phổi cấp cứu", "items": [{"service_id": ctx["xr_service_id"], "priority": "EMERGENCY"}]},
    )
    assert order.status_code == 201, order.text
    item_id = order.json()["items"][0]["id"]

    study_res = client.post(f"/api/v1/diagnostic-items/{item_id}/imaging-study", headers=imaging_staff)
    assert study_res.status_code == 201, study_res.text
    assert study_res.json()["priority"] == "EMERGENCY"


def test_crit05_and_med08_partial_unique_indexes_and_immutability_and_column_sync(
    client: TestClient, test_database_url: str
) -> None:
    # 1. MED-08: ORM column lengths match migration
    assert Patient.__table__.c.citizen_id.type.length == 30  # type: ignore[attr-defined]
    assert Patient.__table__.c.emergency_contact_phone.type.length == 30  # type: ignore[attr-defined]

    # 2. CRIT-05: Direct DB-level concurrent/bypassed duplicate active citizen_id or insurance_number MUST fail via Partial Unique Index
    async def _check_db_constraints() -> None:
        eng = create_async_engine(test_database_url, poolclass=NullPool)
        sessions = async_sessionmaker(eng, expire_on_commit=False)
        async with sessions() as db:
            # Blank/None citizen_id stored as NULL allows multiple patients without CCCD
            p_null_1 = Patient(
                code="P-W1NULL001", full_name="No CCCD 1", date_of_birth=datetime(1990, 1, 1, tzinfo=UTC).date(),
                sex="MALE", citizen_id=None, insurance_number=None, is_active=True,
            )
            p_null_2 = Patient(
                code="P-W1NULL002", full_name="No CCCD 2", date_of_birth=datetime(1991, 1, 1, tzinfo=UTC).date(),
                sex="FEMALE", citizen_id=None, insurance_number=None, is_active=True,
            )
            db.add_all([p_null_1, p_null_2])
            await db.commit()

            # Duplicate active citizen_id directly at DB level must trigger IntegrityError from partial unique index
            p_dup_1 = Patient(
                code="P-W1DUP001", full_name="Dup 1", date_of_birth=datetime(1990, 1, 1, tzinfo=UTC).date(),
                sex="MALE", citizen_id="079201777888", insurance_number="DN4792017778881", is_active=True,
            )
            db.add(p_dup_1)
            await db.commit()

            p_dup_2 = Patient(
                code="P-W1DUP002", full_name="Dup 2", date_of_birth=datetime(1992, 2, 2, tzinfo=UTC).date(),
                sex="FEMALE", citizen_id="079201777888", insurance_number=None, is_active=True,
            )
            db.add(p_dup_2)
            with pytest.raises(IntegrityError):
                await db.commit()
            await db.rollback()

            # Case-insensitive duplicate active insurance_number at DB level must trigger IntegrityError
            p_dup_bhyt = Patient(
                code="P-W1DUP003", full_name="Dup BHYT", date_of_birth=datetime(1993, 3, 3, tzinfo=UTC).date(),
                sex="FEMALE", citizen_id=None, insurance_number="dn4792017778881", is_active=True,
            )
            db.add(p_dup_bhyt)
            with pytest.raises(IntegrityError):
                await db.commit()
            await db.rollback()

            # 3. MED-08: clinical_decision_runs immutability trigger blocks UPDATE/DELETE
            enc_id = (await db.execute(text("SELECT id FROM encounters LIMIT 1"))).scalar_one_or_none()
            if enc_id is not None:
                user_id = (await db.execute(text("SELECT id FROM users LIMIT 1"))).scalar_one()
                cds = ClinicalDecisionRun(
                    encounter_id=enc_id, requested_by=user_id, provider="mock",
                    provider_version="1.0", status="COMPLETED", input_summary="s", limitations="l",
                )
                db.add(cds)
                await db.commit()
                with pytest.raises(DBAPIError):
                    await db.execute(
                        text("UPDATE clinical_decision_runs SET status = 'TAMPERED' WHERE id = :id"),
                        {"id": cds.id},
                    )
                await db.rollback()
        await eng.dispose()

    # Ensure at least one encounter exists for the CDS immutability check
    _setup_clinical_encounter_with_imaging(client)
    asyncio.run(_check_db_constraints())


def test_crit06_hermes_poison_pill_eliminated_when_doctor_reviews_without_hermes(
    client: TestClient, test_database_url: str
) -> None:
    staff = login(client, "imaging_staff")
    doctor = login(client, "doctor")
    patients = client.get("/api/v1/patients?q=DEMO-P001", headers=staff).json()["items"]
    study1 = client.post(
        "/api/v1/studies", headers=staff, json={"patient_id": patients[0]["id"], "description": "Study 1 bypassed Hermes"}
    ).json()
    study2 = client.post(
        "/api/v1/studies", headers=staff, json={"patient_id": patients[0]["id"], "description": "Study 2 normal Hermes"}
    ).json()

    for sid in (study1["id"], study2["id"]):
        up = client.post(
            f"/api/v1/studies/{sid}/dicom",
            headers={**staff, "Content-Type": "application/dicom"},
            content=synthetic_dicom(),
        )
        assert up.status_code == 201
        assert client.post(f"/api/v1/studies/{sid}/ingest", headers=staff).status_code == 200

    # Seed completed AIResult + AI_COMPLETED state on both studies so Hermes can be queued
    async def _seed_ai_completed() -> None:
        eng = create_async_engine(test_database_url, poolclass=NullPool)
        sessions = async_sessionmaker(eng, expire_on_commit=False)
        async with sessions() as db:
            mv = ModelVersion(name="mock-densenet", version="1.0", preprocessing_version="v1", is_mock=True)
            tv = ThresholdVersion(version="v1")
            db.add_all([mv, tv])
            await db.flush()
            for idx, sid in enumerate((study1["id"], study2["id"]), start=1):
                st = await db.get(Study, sid)
                assert st is not None
                st.status = "AI_COMPLETED"
                req_by = st.created_by
                job = AIJob(study_id=st.id, requested_by=req_by, status="COMPLETED", idempotency_key=f"w1-ai-{idx}")
                db.add(job)
                await db.flush()
                from app.modules.ai_results.models import AIRun

                run = AIRun(job_id=job.id, attempt=1, adapter="mock", status="COMPLETED")
                db.add(run)
                await db.flush()
                res = AIResult(
                    study_id=st.id, run_id=run.id, model_version_id=mv.id, threshold_version_id=tv.id,
                    preprocessing_version="v1", summary="Mock summary", is_mock=True, provenance={"provider": "mock"},
                )
                db.add(res)
                await db.flush()
                db.add(AIFinding(result_id=res.id, label="Atelectasis", probability=0.2, description="d"))
            await db.commit()
        await eng.dispose()

    asyncio.run(_seed_ai_completed())

    # Queue Hermes on Study 1 AND Study 2
    assert client.post(f"/api/v1/studies/{study1['id']}/hermes-runs", headers=staff).status_code == 202
    assert client.post(f"/api/v1/studies/{study2['id']}/hermes-runs", headers=staff).status_code == 202

    # Doctor bypasses Hermes on Study 1 BEFORE worker drains
    bypass = client.post(f"/api/v1/studies/{study1['id']}/review-without-hermes", headers=doctor)
    assert bypass.status_code == 200

    # Now worker drains -> must NOT crash with DomainError, and Study 2 MUST reach READY_FOR_REVIEW / NEED_MORE_DATA!
    async def _run_worker_and_check() -> tuple[str, str]:
        eng = create_async_engine(test_database_url, poolclass=NullPool)
        sessions = async_sessionmaker(eng, expire_on_commit=False)
        async with sessions() as db:
            await process_hermes(db)
        async with sessions() as db:
            await process_hermes(db)
        async with sessions() as db:
            r1 = await db.scalar(select(HermesRun).where(HermesRun.study_id == study1["id"]))
            st2 = await db.get(Study, study2["id"])
            assert r1 is not None and st2 is not None
            res = (r1.status, st2.status)
        await eng.dispose()
        return res

    r1_status, st2_status = asyncio.run(_run_worker_and_check())
    assert r1_status in {"CANCELLED", "SKIPPED"}
    assert st2_status in {"READY_FOR_REVIEW", "NEED_MORE_DATA"}


def test_crit07_pool_configured_and_process_ai_releases_row_locks_during_inference(
    client: TestClient, test_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 1. Production/App AsyncEngine pool must enable pool_pre_ping and explicit sizing
    assert app_engine.pool._pre_ping is True

    # 2. Verify process_ai does NOT hold a PostgreSQL FOR UPDATE row lock on Study while awaiting AI HTTP analyze()
    staff = login(client, "imaging_staff")
    patients = client.get("/api/v1/patients?q=DEMO-P001", headers=staff).json()["items"]
    study = client.post(
        "/api/v1/studies", headers=staff, json={"patient_id": patients[0]["id"], "description": "Lock check study"}
    ).json()
    study_id = study["id"]
    assert (
        client.post(
            f"/api/v1/studies/{study_id}/dicom",
            headers={**staff, "Content-Type": "application/dicom"},
            content=synthetic_dicom(),
        ).status_code
        == 201
    )
    assert client.post(f"/api/v1/studies/{study_id}/ingest", headers=staff).status_code == 200
    assert (
        client.post(
            f"/api/v1/studies/{study_id}/ai-jobs", headers=staff, json={"idempotency_key": "lock-probe-wave1-0001"}
        ).status_code
        == 202
    )

    from app.integrations.ai import client as ai_client_mod

    real_adapter = ai_client_mod.get_ai_adapter()
    study_was_unlocked_during_http = False

    class ProbingAdapter:
        async def analyze(self, payload: dict, job_id: str):  # type: ignore[no-untyped-def]
            nonlocal study_was_unlocked_during_http
            probe_eng = create_async_engine(test_database_url, poolclass=NullPool)
            probe_sessions = async_sessionmaker(probe_eng, expire_on_commit=False)
            async with probe_sessions() as probe_db:
                # FOR UPDATE SKIP LOCKED returns None if another transaction holds FOR UPDATE on this Study row!
                locked_row = await probe_db.scalar(
                    select(Study.id).where(Study.id == study_id).with_for_update(skip_locked=True)
                )
                study_was_unlocked_during_http = locked_row is not None
            await probe_eng.dispose()
            return await real_adapter.analyze(payload, job_id)

    monkeypatch.setattr("app.workers.tasks.get_ai_adapter", lambda: ProbingAdapter())

    async def _drain_ai() -> str:
        eng = create_async_engine(test_database_url, poolclass=NullPool)
        sessions = async_sessionmaker(eng, expire_on_commit=False)
        async with sessions() as db:
            await process_ai(db)
        async with sessions() as db:
            st = await db.get(Study, study_id)
            assert st is not None
            status = st.status
        await eng.dispose()
        return status

    final_status = asyncio.run(_drain_ai())
    assert final_status == "AI_COMPLETED"
    assert study_was_unlocked_during_http is True
