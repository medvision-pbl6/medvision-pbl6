import asyncio
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.modules.ai_results import routes as ai_routes
from app.modules.imaging import routes as imaging_routes
from app.services.storage import LocalStorage
from app.workers import tasks
from tests.conftest import login
from tests.test_imaging import synthetic_dicom


def consume(database_url: str, hermes: bool = False) -> None:
    async def run() -> None:
        engine = create_async_engine(database_url, poolclass=NullPool)
        try:
            async with async_sessionmaker(engine, expire_on_commit=False)() as db:
                assert await (tasks.process_hermes(db) if hermes else tasks.process_ai(db))
        finally:
            await engine.dispose()
    asyncio.run(run())


def test_ai_hermes_missing_data_and_provenance(client: TestClient, test_database_url: str,
                                             tmp_path: Path, monkeypatch) -> None:
    local = LocalStorage(str(tmp_path))
    monkeypatch.setattr(imaging_routes, "storage", local)
    monkeypatch.setattr(tasks, "storage", local)
    monkeypatch.setattr(settings, "INTEGRATION_MODE", "mock")
    from app.integrations.contracts import Evidence
    from app.integrations.hermes.client import DevelopmentHermesAdapter

    class CategorizedHermes(DevelopmentHermesAdapter):
        async def assess(self, payload, key):
            response = await super().assess(payload, key)
            response.evidence.extend([
                Evidence(category="SUPPORTING", description="Synthetic supporting evidence"),
                Evidence(category="CONTRADICTING", description="Synthetic contradicting evidence"),
            ])
            return response

    monkeypatch.setattr(tasks, "get_hermes_adapter", CategorizedHermes)
    staff = login(client, "imaging_staff")
    patient = next(p for p in client.get("/api/v1/patients", headers=staff).json()["items"] if p["code"] == "DEMO-P001")
    study = client.post("/api/v1/studies", headers=staff, json={
        "patient_id": patient["id"], "description": "Synthetic integration test",
    }).json()["id"]
    prefix = f"/api/v1/studies/{study}"
    uploaded = client.post(prefix + "/dicom", headers={**staff, "Content-Type": "application/dicom"},
                           content=synthetic_dicom())
    assert uploaded.status_code == 201
    assert client.post(prefix + "/ingest", headers=staff).status_code == 200
    payload = {"idempotency_key": uuid4().hex}
    job = client.post(prefix + "/ai-jobs", headers=staff, json=payload)
    assert job.status_code == 202, job.text
    assert client.post(prefix + "/ai-jobs", headers=staff, json=payload).json()["id"] == job.json()["id"]
    consume(test_database_url)
    ai = client.get(prefix + "/ai", headers=staff).json()
    assert ai["jobs"][0]["status"] == "COMPLETED", ai
    admin = login(client, "admin")
    jobs = client.get("/api/v1/admin/ai-jobs?status=COMPLETED", headers=admin).json()
    assert any(row["id"] == job.json()["id"] for row in jobs["items"])
    detail = client.get("/api/v1/admin/ai-jobs/" + job.json()["id"], headers=admin).json()
    assert detail["runs"][0]["attempt"] == 1 and detail["runs"][0]["status"] == "COMPLETED"
    assert client.get("/api/v1/admin/ai-jobs?q=nonexistent-study", headers=admin).json()["total"] == 0
    result = ai["results"][0]
    assert result["is_mock"] and result["model"]["version"] == "mock-1"
    assert result["findings"][0]["localizations"][0]["instance_id"] == uploaded.json()["id"]
    assert client.post(prefix + "/hermes-runs", headers=staff).status_code == 202
    consume(test_database_url, hermes=True)
    assert client.get(prefix, headers=staff).json()["status"] == "NEED_MORE_DATA"
    assert client.post(prefix + "/hermes-runs", headers=staff).status_code == 422
    assert client.put(prefix + "/clinical", headers=staff, json={"chief_complaint": "Synthetic symptom"}).status_code == 200
    assert client.post(prefix + "/hermes-runs", headers=staff).status_code == 202
    consume(test_database_url, hermes=True)
    assert client.get(prefix, headers=staff).json()["status"] == "READY_FOR_REVIEW"
    hermes = client.get(prefix + "/hermes", headers=staff).json()["assessments"]
    assert len(hermes) == 2 and all(row["is_mock"] for row in hermes)
    assert {e["category"] for e in hermes[0]["evidence"]} == {"UNSPECIFIED", "SUPPORTING", "CONTRADICTING"}
    assert client.get(prefix + "/ai", headers=staff).json()["results"][0] == result
    patient_headers = login(client, "patient1")
    assert client.get(prefix + "/ai", headers=patient_headers).status_code == 403
    assert client.get(prefix + "/hermes", headers=patient_headers).status_code == 403

    doctor = login(client, "doctor")
    assert client.post(prefix + "/review/start", headers=staff).status_code == 403
    assert client.post(prefix + "/review/start", headers=doctor).status_code == 200
    assert client.post(prefix + "/review/complete", headers=doctor).status_code == 422
    finding_id = result["findings"][0]["id"]
    for action in ("ACCEPT", "EDIT", "REJECT"):
        response = client.post(prefix + "/review/items", headers=doctor, json={
            "action": action, "original_finding_id": finding_id,
            "correction": "Independent synthetic correction" if action == "EDIT" else "",
            "reason": "Synthetic review reason",
        })
        assert response.status_code == 201, response.text
    assert client.post(prefix + "/review/items", headers=doctor, json={
        "action": "ADD", "correction": "Independent doctor finding",
    }).status_code == 201
    assert client.post(prefix + "/review/annotations", headers=doctor, json={
        "instance_id": uploaded.json()["id"], "note": "Synthetic annotation", "x": 1, "y": 1,
    }).status_code == 201
    assert client.get(prefix + "/ai", headers=doctor).json()["results"][0] == result
    assert client.post(prefix + "/review/complete", headers=doctor).status_code == 200
    assert client.post(prefix + "/review/items", headers=doctor, json={
        "action": "ADD", "correction": "Too late",
    }).status_code == 409
    report = client.post(prefix + "/reports", headers=doctor, json={
        "content": "Synthetic doctor-authored report. Test only.",
    })
    assert report.status_code == 201, report.text
    version = report.json()
    report_url = f"/api/v1/reports/{version['id']}"
    released_url = f"/api/v1/reports/released/{version['id']}"
    assert client.get(released_url, headers=patient_headers).status_code == 404
    assert client.get(prefix + "/reports", headers=patient_headers).json()["versions"] == []
    assert client.post(report_url + "/release", headers=doctor, json={
        "confirmed": True, "revision": 1,
    }).status_code == 409
    assert client.post(report_url + "/sign", headers=staff, json={
        "confirmed": True, "revision": 1,
    }).status_code == 403
    assert client.post(report_url + "/sign", headers=doctor, json={
        "confirmed": True, "revision": 99,
    }).status_code == 409
    assert client.post(report_url + "/sign", headers=doctor, json={
        "confirmed": True, "revision": 1,
    }).status_code == 200
    assert client.get(prefix + "/reports", headers=patient_headers).json()["versions"] == []
    assert client.post(prefix + "/reports", headers=doctor, json={
        "content": "Cannot overwrite signed content", "revision": 1,
    }).status_code == 422
    assert client.post(report_url + "/release", headers=doctor, json={
        "confirmed": True, "revision": 1,
    }).status_code == 200
    versions = client.get(prefix + "/reports", headers=patient_headers).json()["versions"]
    assert len(versions) == 1 and versions[0]["content"] == version["content"]
    released = client.get("/api/v1/reports/released", headers=patient_headers)
    assert released.status_code == 200, released.text
    assert any(row["id"] == version["id"] for row in released.json()["items"])
    assert client.get(released_url, headers=patient_headers).json()["content"] == version["content"]
    assert client.get("/api/v1/reports/released", headers=staff).status_code == 403
    other = login(client, "patient2")
    assert client.get(released_url, headers=other).status_code == 404
    assert all(row["id"] != version["id"] for row in client.get("/api/v1/reports/released", headers=other).json()["items"])
    assert client.get(prefix + "/reports", headers=other).status_code == 404
    amendment = client.post(prefix + "/reports", headers=doctor, json={
        "content": "Synthetic amended report", "amendment_reason": "Synthetic correction",
    })
    assert amendment.status_code == 201 and amendment.json()["number"] == 2
    assert len(client.get(prefix + "/reports", headers=patient_headers).json()["versions"]) == 1
    assert client.get(prefix + "/ai", headers=doctor).json()["results"][0] == result

    import psycopg
    import pytest
    from sqlalchemy.engine import make_url

    url = make_url(test_database_url).set(drivername="postgresql").render_as_string(hide_password=False)
    for sql, row_id in [
        ("UPDATE ai_findings SET description = 'tampered' WHERE id = %s", finding_id),
        ("UPDATE report_versions SET content = 'tampered' WHERE id = %s", version["id"]),
    ]:
        with psycopg.connect(url) as connection, pytest.raises(psycopg.errors.CheckViolation):
            connection.execute(sql, (row_id,))


def test_ai_failure_is_bounded_and_worker_imports_standalone(client: TestClient, test_database_url: str,
                                                          tmp_path: Path, monkeypatch) -> None:
    import subprocess

    local = LocalStorage(str(tmp_path))
    monkeypatch.setattr(imaging_routes, "storage", local)
    monkeypatch.setattr(tasks, "storage", local)
    monkeypatch.setattr(settings, "INTEGRATION_MODE", "http")
    monkeypatch.setattr(settings, "AI_SERVICE_BASE_URL", "http://127.0.0.1:1")
    monkeypatch.setattr(ai_routes, "dicom_compatibility_code", lambda path: None)
    staff = login(client, "imaging_staff")
    patient = client.get("/api/v1/patients", headers=staff).json()["items"][0]
    study = client.post("/api/v1/studies", headers=staff, json={
        "patient_id": patient["id"], "description": "Synthetic failure test",
    }).json()["id"]
    prefix = f"/api/v1/studies/{study}"
    assert client.post(prefix + "/dicom", headers={**staff, "Content-Type": "application/dicom"},
                       content=synthetic_dicom()).status_code == 201
    assert client.post(prefix + "/ingest", headers=staff).status_code == 200
    assert client.post(prefix + "/ai-jobs", headers=staff, json={"idempotency_key": uuid4().hex}).status_code == 202
    for _ in range(3):
        consume(test_database_url)
    output = client.get(prefix + "/ai", headers=staff).json()
    assert output["jobs"][0]["status"] == "FAILED"
    assert len(output["runs"]) == 3 and output["results"] == []
    assert client.get(prefix, headers=staff).json()["status"] == "INGESTED"
    assert client.get(prefix + "/imaging", headers=staff).status_code == 200
    result = subprocess.run(["python", "-c",
                             "import app.workers.tasks; from app.db.base import Base; assert 'users' in Base.metadata.tables"],
                            capture_output=True, check=False)
    assert result.returncode == 0, result.stderr.decode()
