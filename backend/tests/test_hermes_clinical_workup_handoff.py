"""Synthetic database proof of order routing; no Hermes provider is invoked."""

import asyncio
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.integrations.contracts import HermesResponse
from app.modules.ai_results.models import (
    AIJob,
    AIResult,
    AIRun,
    ModelVersion,
    ThresholdVersion,
)
from app.modules.auth.models import User
from app.modules.hermes.models import (
    HermesAssessment,
    HermesClinicalWorkup,
    HermesClinicalWorkupTest,
    HermesRun,
)
from app.modules.hospital.models import (
    Department,
    Encounter,
    Floor,
    Room,
    ServiceCatalog,
)
from app.modules.patients.models import Patient
from app.modules.studies.models import Study
from tests.conftest import login


def test_workup_contract_rejects_mock_and_duplicate_candidates():
    base = {"service_version": "test", "assessment": "Synthetic", "draft_report": ""}
    suggestion = {"service_code": "CBC", "reason": "Synthetic only"}
    assert len(HermesResponse(**base, is_mock=False, workup_tests=[suggestion]).workup_tests) == 1
    for change in ({"is_mock": True, "workup_tests": [suggestion]},
                   {"is_mock": False, "workup_tests": [suggestion, suggestion]},
                   {"is_mock": False, "workup_tests": [{"service_code": "UNKNOWN", "reason": "X"}]}):
        with pytest.raises(ValidationError):
            HermesResponse(**base, **change)


def test_doctor_approved_workup_routes_to_both_queues_and_waits_for_provider(client, test_database_url, monkeypatch):
    engine = create_async_engine(test_database_url, poolclass=NullPool)

    async def seed_fixture():
        async with async_sessionmaker(engine, expire_on_commit=False)() as db:
            doctor = await db.scalar(select(User).where(User.email == "doctor@example.com"))
            patient = await db.scalar(select(Patient).where(Patient.code == "DEMO-P001"))
            floor = Floor(code="WK-F1", name="Synthetic floor", sort_order=1)
            db.add(floor); await db.flush()
            clinic = Department(code="WK-CLINIC", name_vi="Synthetic clinic", kind="CLINICAL")
            lab = Department(code="WK-LAB", name_vi="Synthetic lab", kind="DIAGNOSTIC")
            imaging = Department(code="WK-IMG", name_vi="Synthetic imaging", kind="DIAGNOSTIC")
            db.add_all([clinic, lab, imaging]); await db.flush()
            clinic_room = Room(department_id=clinic.id, floor_id=floor.id,
                               code="WK-C", name="Clinic", room_type="CONSULTATION")
            lab_room = Room(department_id=lab.id, floor_id=floor.id,
                            code="WK-L", name="Lab", room_type="LAB")
            image_room = Room(department_id=imaging.id, floor_id=floor.id,
                              code="WK-I", name="Imaging", room_type="IMAGING")
            db.add_all([clinic_room, lab_room, image_room]); await db.flush()
            db.add_all([
                ServiceCatalog(code="CBC", name_vi="CBC synthetic", category="LAB",
                               default_department_id=lab.id, default_room_id=lab_room.id, price=0),
                ServiceCatalog(code="CHEST_CT", name_vi="CT synthetic", category="IMAGING",
                               default_department_id=imaging.id, default_room_id=image_room.id, price=0),
            ])
            encounter = Encounter(code="WK-" + uuid4().hex[:12], patient_id=patient.id,
                                  created_by=doctor.id, primary_doctor_id=doctor.id,
                                  room_id=clinic_room.id, reason_for_visit="Synthetic only",
                                  status="IN_CONSULTATION")
            db.add(encounter); await db.flush()
            study = Study(code="WK-S-" + uuid4().hex[:12], patient_id=patient.id,
                          encounter_id=encounter.id, created_by=doctor.id,
                          description="Synthetic Hermes workup test", status="NEED_MORE_DATA")
            db.add(study); await db.flush()
            model = ModelVersion(name="synthetic", version="test", preprocessing_version="test", is_mock=False)
            threshold = ThresholdVersion(version="workup-test")
            job = AIJob(study_id=study.id, requested_by=doctor.id, status="COMPLETED",
                        idempotency_key=uuid4().hex)
            db.add_all([model, threshold, job]); await db.flush()
            ai_run = AIRun(job_id=job.id, attempt=1, adapter="test", status="COMPLETED")
            db.add(ai_run); await db.flush()
            ai = AIResult(study_id=study.id, run_id=ai_run.id,
                          model_version_id=model.id, threshold_version_id=threshold.id,
                          preprocessing_version="test", is_mock=False, summary="Synthetic",
                          provenance={"provider": "real", "checkpoint_sha256": "a" * 64})
            db.add(ai); await db.flush()
            hermes_run = HermesRun(study_id=study.id, ai_result_id=ai.id,
                                   adapter="http", status="COMPLETED")
            db.add(hermes_run); await db.flush()
            assessment = HermesAssessment(run_id=hermes_run.id, study_id=study.id,
                                          assessment="Synthetic candidate only", draft_report="",
                                          service_version="test", is_mock=False)
            db.add(assessment); await db.flush()
            workup = HermesClinicalWorkup(assessment_id=assessment.id, study_id=study.id,
                                          ai_result_id=ai.id, encounter_id=encounter.id,
                                          status="PROPOSED")
            db.add(workup); await db.flush()
            db.add_all([HermesClinicalWorkupTest(workup_id=workup.id, service_code=code,
                                                 reason="Synthetic candidate", status="CANDIDATE")
                        for code in ("CBC", "CRP", "CHEST_CT")])
            await db.commit()
            return str(study.id), str(assessment.id)

    study_id, assessment_id = asyncio.run(seed_fixture())
    try:
        doctor = login(client, "doctor")
        path = f"/api/v1/studies/{study_id}/hermes-workup"
        before = client.post(path + "/approve", headers=doctor,
                             json={"assessment_id": assessment_id,
                                   "service_codes": ["CBC", "CHEST_CT"]})
        assert before.status_code == 409
        assert before.json()["error"]["code"] == "HERMES_WORKUP_SOURCE_NOT_APPROVED"
        monkeypatch.setattr(settings, "HERMES_PROVIDER", "http")  # disposable synthetic DB only
        monkeypatch.setattr(settings, "HERMES_CLINICAL_WORKUP_ORDERS_ENABLED", True)
        missing_catalog = client.post(path + "/approve", headers=doctor,
                                      json={"assessment_id": assessment_id, "service_codes": ["CRP"]})
        assert missing_catalog.status_code == 422
        assert missing_catalog.json()["error"]["code"] == "HERMES_WORKUP_SERVICE_UNCONFIGURED"
        approved = client.post(path + "/approve", headers=doctor,
                               json={"assessment_id": assessment_id,
                                     "service_codes": ["CBC", "CHEST_CT"]})
        assert approved.status_code == 201, approved.text
        assert approved.json()["workup"]["status"] == "ORDERED"
        assert len(approved.json()["items"]) == 2
        repeated = client.post(path + "/approve", headers=doctor,
                               json={"assessment_id": assessment_id, "service_codes": ["CBC"]})
        assert repeated.status_code == 409

        lab = login(client, "lab_staff")
        imaging = login(client, "imaging_staff")
        lab_queue = client.get("/api/v1/diagnostic-orders/queue?category=LAB", headers=lab)
        image_queue = client.get("/api/v1/diagnostic-orders/queue?category=IMAGING", headers=imaging)
        assert lab_queue.status_code == image_queue.status_code == 200
        assert [row["service"]["code"] for row in lab_queue.json()] == ["CBC"]
        assert [row["service"]["code"] for row in image_queue.json()] == ["CHEST_CT"]
        lab_id, image_id = lab_queue.json()[0]["id"], image_queue.json()[0]["id"]
        denied = client.post(f"/api/v1/diagnostic-items/{image_id}/result", headers=lab,
                             json={"value": "SYNTHETIC"})
        assert denied.status_code == 403
        done_lab = client.post(f"/api/v1/diagnostic-items/{lab_id}/result", headers=lab,
                               json={"value": "SYNTHETIC"})
        assert done_lab.status_code == 200, done_lab.text
        assert client.get(path, headers=doctor).json()["workup"]["status"] == "ORDERED"
        done_image = client.post(f"/api/v1/diagnostic-items/{image_id}/result", headers=imaging,
                                 json={"value": "SYNTHETIC"})
        assert done_image.status_code == 200, done_image.text
        final = client.get(path, headers=doctor).json()
        assert final["workup"]["status"] == "RESULTS_VERIFIED_APP"
        assert final["workup"]["reassessment_state"] == "BLOCKED_PROVIDER"
        assert final["reassessment_gate"] == "HERMES_CLINICAL_PROVIDER_NOT_APPROVED"
        assert final["result_confirmation"] == "APPLICATION_VERIFIED_ONLY"

        async def count_runs():
            async with async_sessionmaker(engine, expire_on_commit=False)() as db:
                return await db.scalar(select(func.count()).select_from(HermesRun).where(
                    HermesRun.study_id == UUID(study_id)))
        assert asyncio.run(count_runs()) == 1  # No automatic PHI inference.
    finally:
        asyncio.run(engine.dispose())
