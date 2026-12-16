import uuid
from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import csrf_protect, get_current_user
from app.core.errors import AppError
from app.db.session import get_db
from app.integrations.storage import ObjectStorage, get_storage
from app.models.case import Case
from app.models.report import GeneratedReport
from app.models.specialist import SpecialistOpinion
from app.models.user import User
from app.services.audit import record_audit
from app.services.reports import create_specialist_report

router = APIRouter(prefix="/reports", tags=["reports"], dependencies=[Depends(csrf_protect)])


@router.post("/cases/{case_id}/specialist")
def generate_specialist_report(case_id: uuid.UUID, user: User = Depends(get_current_user),
                               db: Session = Depends(get_db), storage: ObjectStorage = Depends(get_storage)):
    if "specialist" not in user.role_names and "admin" not in user.role_names:
        raise AppError("forbidden", "Only specialists or administrators can generate reports.", 403)
    case = db.get(Case, case_id)
    if case is None:
        raise AppError("not_found", "Case not found.", 404)
    opinion = db.scalar(
        select(SpecialistOpinion).where(
            SpecialistOpinion.case_id == case_id,
            SpecialistOpinion.status == "submitted",
        ).order_by(SpecialistOpinion.version.desc()).limit(1)
    )
    if opinion is None:
        raise AppError("opinion_not_submitted", "A submitted specialist opinion is required.", 409)
    existing = db.scalar(
        select(GeneratedReport).where(
            GeneratedReport.case_id == case_id,
            GeneratedReport.report_type == "specialist",
            GeneratedReport.version == opinion.version,
        )
    )
    if existing:
        return {"id": str(existing.id), "report_type": existing.report_type, "version": existing.version}
    report = create_specialist_report(db, storage, case_id, opinion)
    record_audit(db, action="report.generated", actor_user_id=user.id, entity_type="report",
                 entity_id=str(report.id), details={"report_type": "specialist", "version": opinion.version})
    db.commit()
    return {"id": str(report.id), "report_type": report.report_type, "version": report.version}


@router.get("/cases/{case_id}")
def list_reports(case_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    case = db.get(Case, case_id)
    if case is None:
        raise AppError("not_found", "Case not found.", 404)
    if case.user_id != user.id and not {"specialist", "admin"} & set(user.role_names):
        raise AppError("forbidden", "You do not have access to this report.", 403)
    reports = db.scalars(select(GeneratedReport).where(GeneratedReport.case_id == case_id).order_by(GeneratedReport.created_at.desc())).all()
    return [{"id": str(r.id), "report_type": r.report_type, "version": r.version, "created_at": r.created_at} for r in reports]


@router.get("/{report_id}/file")
def report_file(report_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db),
                storage: ObjectStorage = Depends(get_storage)):
    report = db.get(GeneratedReport, report_id)
    if report is None:
        raise AppError("not_found", "Report not found.", 404)
    case = db.get(Case, report.case_id)
    if case is None or (case.user_id != user.id and not {"specialist", "admin"} & set(user.role_names)):
        raise AppError("forbidden", "You do not have access to this report.", 403)
    record_audit(db, action="report.viewed", actor_user_id=user.id, entity_type="report",
                 entity_id=str(report.id), details={"sha256": report.sha256})
    db.commit()
    return Response(storage.get(report.storage_key), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{report.report_type}-v{report.version}.pdf"',
                             "Cache-Control": "private, no-store"})
