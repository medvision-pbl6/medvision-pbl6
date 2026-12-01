from datetime import date
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select

from app.core.errors import DomainError
from app.db.base import utcnow
from app.modules.audit.service import record
from app.modules.auth.dependencies import Actor, CurrentActor, Db, require
from app.modules.auth.models import User
from app.modules.doctor_review.routes import assigned
from app.modules.patients.models import Patient
from app.modules.reports.models import Report, ReportVersion
from app.modules.studies.models import Study
from app.modules.studies.service import accessible_study
from app.modules.studies.state_machine import transition
from app.repositories.common import get_row, serialize

router = APIRouter(tags=["reports"])
Writer = Annotated[Actor, Depends(require("reports.write"))]


class DraftInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content: str = Field(min_length=1, max_length=50000)
    revision: int | None = Field(default=None, ge=1)
    amendment_reason: str = Field(default="", max_length=5000)


class ConfirmInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirmed: Literal[True]
    revision: int = Field(ge=1)


async def _serialize_versions_with_signer(db: Db, versions: list[ReportVersion]) -> list[dict[str, Any]]:
    signer_ids = list({v.signed_by for v in versions if v.signed_by is not None})
    signer_map: dict[UUID, str] = {}
    if signer_ids:
        for uid, name in (await db.execute(select(User.id, User.display_name).where(User.id.in_(signer_ids)))).all():
            signer_map[uid] = name
    return [
        {
            **serialize(v),
            "signed_by_name": signer_map.get(v.signed_by) if v.signed_by is not None else None,
        }
        for v in versions
    ]


@router.get("/studies/{study_id}/reports")
async def reports(study_id: UUID, request: Request, db: Db, actor: CurrentActor, own: bool = False) -> dict[str, Any]:
    await accessible_study(db, study_id, actor)
    internal = "reports.write" in actor.permissions and not own
    if not internal and "reports.read-own" not in actor.permissions:
        raise DomainError("FORBIDDEN", "Reports are restricted to doctors and the patient", 403)
    if not internal:
        owns = await db.scalar(select(Patient.id).join(Study, Study.patient_id == Patient.id)
                               .where(Study.id == study_id, Patient.user_id == actor.id))
        if owns is None:
            raise DomainError("NOT_FOUND", "Report not found", 404)
    report = await db.scalar(select(Report).where(Report.study_id == study_id))
    if report is None:
        return {"versions": []}
    statement = select(ReportVersion).where(ReportVersion.report_id == report.id)
    if not internal:
        statement = statement.where(ReportVersion.released_at.is_not(None))
    versions = list(await db.scalars(statement.order_by(ReportVersion.number.desc())))
    serialized_versions = await _serialize_versions_with_signer(db, versions)
    record(db, actor.id, "report.read", "report", report.id, study_id, request)
    await db.commit()
    return {"versions": serialized_versions}


@router.post("/studies/{study_id}/reports", status_code=201)
async def save(study_id: UUID, payload: DraftInput, request: Request, db: Db, actor: Writer) -> dict[str, Any]:
    study = await accessible_study(db, study_id, actor, lock=True)
    assigned(study, actor)
    if study.status not in {"REVIEWED", "SIGNED", "RELEASED"}:
        raise DomainError("REPORT_NOT_READY", "Complete doctor review before authoring a report")
    if not payload.content.strip():
        raise DomainError("EMPTY_REPORT", "Report content is required", 422)
    report = await db.scalar(select(Report).where(Report.study_id == study_id))
    if report is None:
        report = Report(study_id=study_id, latest_version=0)
        db.add(report)
        await db.flush()
    latest = await db.scalar(select(ReportVersion).where(ReportVersion.report_id == report.id)
                             .order_by(ReportVersion.number.desc()).limit(1))
    if latest and latest.signed_at is None:
        if payload.revision != latest.revision:
            raise DomainError("STALE_REVISION", "Report changed; reload before saving")
        latest.content = payload.content
        latest.revision += 1
        row = latest
    else:
        if latest and not payload.amendment_reason.strip():
            raise DomainError("AMENDMENT_REASON_REQUIRED", "A new version requires an amendment reason", 422)
        report.latest_version += 1
        row = ReportVersion(report_id=report.id, number=report.latest_version, revision=1,
                            content=payload.content, author_id=actor.id, amendment_reason=payload.amendment_reason)
        db.add(row)
        await db.flush()
    record(db, actor.id, "report.draft", "report_version", row.id, study_id, request)
    await db.commit()
    return (await _serialize_versions_with_signer(db, [row]))[0]


@router.post("/reports/{version_id}/sign")
async def sign(version_id: UUID, payload: ConfirmInput, request: Request, db: Db,
               actor: Annotated[Actor, Depends(require("reports.sign"))]) -> dict[str, Any]:
    version = await get_row(db, ReportVersion, version_id)
    report = await get_row(db, Report, version.report_id)
    study = await accessible_study(db, report.study_id, actor, lock=True)
    assigned(study, actor)
    await db.refresh(report)
    await db.refresh(version)
    if version.number != report.latest_version or version.signed_at or version.revision != payload.revision:
        raise DomainError("STALE_OR_SIGNED", "Reload the latest unsigned report before signing")
    if study.status not in {"REVIEWED", "SIGNED", "RELEASED"} or not version.content.strip():
        raise DomainError("REPORT_NOT_READY", "Report is not ready for sign-off")
    version.signed_by = actor.id
    version.signed_at = utcnow()
    if study.status == "REVIEWED":
        transition(db, study, "SIGNED", actor.id, request=request)
    record(db, actor.id, "report.sign", "report_version", version.id, study.id, request)
    await db.commit()
    return (await _serialize_versions_with_signer(db, [version]))[0]


@router.post("/reports/{version_id}/release")
async def release(version_id: UUID, payload: ConfirmInput, request: Request, db: Db,
                  actor: Annotated[Actor, Depends(require("reports.release"))]) -> dict[str, Any]:
    version = await get_row(db, ReportVersion, version_id)
    report = await get_row(db, Report, version.report_id)
    study = await accessible_study(db, report.study_id, actor, lock=True)
    assigned(study, actor)
    await db.refresh(report)
    await db.refresh(version)
    if version.number != report.latest_version or not version.signed_at or version.revision != payload.revision:
        raise DomainError("REPORT_NOT_SIGNED", "Release requires the latest signed report")
    if version.released_at is None:
        version.released_at = utcnow()
        if study.status == "SIGNED":
            transition(db, study, "RELEASED", actor.id, request=request)

            if study.diagnostic_order_item_id:
                from app.modules.hospital.care_routes import verify_diagnostic_item
                from app.modules.hospital.models import DiagnosticOrderItem
                item = await get_row(db, DiagnosticOrderItem, study.diagnostic_order_item_id, lock=True)
                if item.status in {"WAITING", "IN_PROGRESS"}:
                    await verify_diagnostic_item(db, item, actor.id, request=request, verifier_name=actor.display_name)

        elif study.status != "RELEASED":
            raise DomainError("REPORT_NOT_READY", "Study is not ready for release")
        record(db, actor.id, "report.release", "report_version", version.id, study.id, request)
        await db.commit()
    return (await _serialize_versions_with_signer(db, [version]))[0]

PatientReader = Annotated[Actor, Depends(require("reports.read-own"))]


def released_query(actor: Actor) -> Any:
    return (select(ReportVersion, Study, User.display_name)
            .join(Report, Report.id == ReportVersion.report_id)
            .join(Study, Study.id == Report.study_id)
            .join(Patient, Patient.id == Study.patient_id)
            .join(User, User.id == ReportVersion.signed_by)
            .where(Patient.user_id == actor.id, ReportVersion.released_at.is_not(None)))


@router.get("/reports/released")
async def released_reports(request: Request, db: Db, actor: PatientReader,
                           q: str = Query("", max_length=100), from_date: date | None = None,
                           to_date: date | None = None, page: int = Query(1, ge=1),
                           page_size: int = Query(20, ge=1, le=100)) -> dict[str, Any]:
    statement = released_query(actor).where(or_(Study.code.ilike(f"%{q}%"), Study.description.ilike(f"%{q}%")))
    if from_date:
        statement = statement.where(func.date(ReportVersion.released_at) >= from_date)
    if to_date:
        statement = statement.where(func.date(ReportVersion.released_at) <= to_date)
    total = await db.scalar(select(func.count()).select_from(statement.subquery()))
    rows = (await db.execute(statement.order_by(ReportVersion.released_at.desc(), ReportVersion.id)
                            .offset((page - 1) * page_size).limit(page_size))).all()
    record(db, actor.id, "report.list", "report", request=request)
    await db.commit()
    return {"items": [{"id": version.id, "study_id": study.id, "study_code": study.code,
                       "description": study.description, "number": version.number,
                       "released_at": version.released_at, "signed_at": version.signed_at,
                       "doctor_name": doctor} for version, study, doctor in rows],
            "total": total, "page": page, "page_size": page_size}


@router.get("/reports/released/{version_id}")
async def released_report(version_id: UUID, request: Request, db: Db, actor: PatientReader) -> dict[str, Any]:
    row = (await db.execute(released_query(actor).where(ReportVersion.id == version_id))).first()
    if row is None:
        raise DomainError("NOT_FOUND", "Released report not found", 404)
    version, study, doctor = row
    record(db, actor.id, "report.read", "report_version", version.id, study.id, request)
    await db.commit()
    return {**serialize(version), "study_id": study.id, "study_code": study.code,
            "description": study.description, "doctor_name": doctor}
