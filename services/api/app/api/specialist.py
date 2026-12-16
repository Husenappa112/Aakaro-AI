import uuid
from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import csrf_protect, require_roles
from app.core.errors import AppError
from app.db.session import get_db
from app.integrations.storage import ObjectStorage, get_storage
from app.models.case import Case, CaseImage
from app.models.enums import CaseStatus
from app.models.specialist import SpecialistAssignment, SpecialistOpinion
from app.models.user import User
from app.schemas.specialist import OpinionIn, OpinionOut, SpecialistCaseOut, SpecialistImageOut
from app.services import specialist as svc
from app.services.audit import record_audit
from app.services.case_state import transition
from app.services.notifications import queue_notification

router = APIRouter(prefix="/specialist", tags=["specialist"], dependencies=[Depends(csrf_protect)])


def opinion_out(opinion: SpecialistOpinion | None) -> OpinionOut | None:
    if opinion is None:
        return None
    return OpinionOut.model_validate(opinion)


@router.get("/cases", response_model=list[SpecialistCaseOut])
def inbox(user: User = Depends(require_roles("specialist")), db: Session = Depends(get_db)):
    profile = svc.verified_profile(db, user)
    assignments = db.scalars(
        select(SpecialistAssignment).where(
            SpecialistAssignment.specialist_id == profile.id,
            SpecialistAssignment.status.in_(("active", "completed")),
        )
    ).all()
    result = []
    for assignment in assignments:
        case = db.get(Case, assignment.case_id)
        if case is None:
            continue
        opinion = db.scalar(
            select(SpecialistOpinion).where(
                SpecialistOpinion.case_id == case.id,
                SpecialistOpinion.specialist_id == profile.id,
            ).order_by(SpecialistOpinion.version.desc()).limit(1)
        )
        imgs = db.scalars(select(CaseImage).where(CaseImage.case_id == case.id, CaseImage.deleted_at.is_(None))).all()
        result.append(SpecialistCaseOut(
            id=case.id, case_ref=case.case_ref, status=case.status,
            clinical_question=case.clinical_question, submitted_at=case.submitted_at,
            image_count=len(imgs),
            images=[SpecialistImageOut(id=i.id, modality=i.modality, original_filename=i.original_filename, content_type=i.content_type) for i in imgs],
            opinion=opinion_out(opinion),
        ))
    return result


@router.get("/cases/{case_id}/images/{image_id}/file")
def specialist_image_file(case_id: uuid.UUID, image_id: uuid.UUID,
                          user: User = Depends(require_roles("specialist")),
                          db: Session = Depends(get_db),
                          storage: ObjectStorage = Depends(get_storage)):
    case, _ = svc.owned_assignment(db, user, case_id)
    img = db.get(CaseImage, image_id)
    if img is None or img.case_id != case.id or img.deleted_at is not None:
        raise AppError("not_found", "Image not found.", 404)
    record_audit(db, action="image.viewed", actor_user_id=user.id, entity_type="case", entity_id=str(case.id),
                 details={"image_id": str(img.id), "role": "specialist"})
    db.commit()
    return Response(storage.get(img.storage_key), media_type=img.content_type,
                    headers={"Cache-Control": "private, no-store"})


@router.post("/cases/{case_id}/start")
def start_review(case_id: uuid.UUID, user: User = Depends(require_roles("specialist")), db: Session = Depends(get_db)):
    case, _ = svc.owned_assignment(db, user, case_id)
    if case.status == CaseStatus.ASSIGNED:
        transition(case, CaseStatus.IN_REVIEW)
    db.commit()
    return {"case_status": case.status}


@router.post("/cases/{case_id}/request-info")
def request_more_info(case_id: uuid.UUID, user: User = Depends(require_roles("specialist")), db: Session = Depends(get_db)):
    case, _ = svc.owned_assignment(db, user, case_id)
    if case.status == CaseStatus.ASSIGNED:
        transition(case, CaseStatus.IN_REVIEW)
    if case.status == CaseStatus.IN_REVIEW:
        transition(case, CaseStatus.AWAITING_INFORMATION)
        queue_notification(db, case.user_id, case.id, "in_app", "case.awaiting_information")
        record_audit(db, action="case.awaiting_information", actor_user_id=user.id, entity_type="case", entity_id=str(case.id))
    db.commit()
    return {"case_status": case.status}


@router.put("/cases/{case_id}/opinion", response_model=OpinionOut)
def save_opinion(case_id: uuid.UUID, body: OpinionIn,
                 user: User = Depends(require_roles("specialist")), db: Session = Depends(get_db)):
    opinion = svc.save_opinion(db, user, case_id, body)
    db.commit()
    return OpinionOut.model_validate(opinion)


@router.post("/cases/{case_id}/submit", response_model=OpinionOut)
def submit(case_id: uuid.UUID, user: User = Depends(require_roles("specialist")), db: Session = Depends(get_db)):
    opinion = svc.submit_opinion(db, user, case_id)
    db.commit()
    return OpinionOut.model_validate(opinion)
