import uuid
from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.api.deps import csrf_protect, require_roles
from app.core.errors import AppError
from app.core.time import utcnow
from app.db.session import get_db
from app.models.case import Case
from app.models.specialist import SpecialistAssignment
from app.models.user import SpecialistProfile, User
from app.schemas.admin import AdminCaseOut, AdminUserOut, AssignIn, ConfigIn, SpecialistVerifyIn
from app.services import config as config_svc
from app.services.audit import record_audit
from app.services.specialist import assign_case

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(csrf_protect)])


@router.get("/users", response_model=list[AdminUserOut])
def users(actor: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    all_users = db.scalars(select(User).order_by(User.created_at.desc()).limit(200)).all()
    profiles = {p.user_id: p.verification_status for p in db.scalars(select(SpecialistProfile)).all()}
    return [
        AdminUserOut(id=u.id, email=u.email, full_name=u.full_name, roles=u.role_names,
                     is_active=u.is_active, deletion_requested_at=u.deletion_requested_at,
                     specialist_verification_status=profiles.get(u.id))
        for u in all_users
    ]


@router.get("/cases", response_model=list[AdminCaseOut])
def list_cases(status: str | None = None, actor: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    stmt = select(Case).order_by(Case.created_at.desc()).limit(200)
    if status:
        stmt = stmt.where(Case.status == status)
    cases = db.scalars(stmt).all()
    users_by_id = {u.id: u.email for u in db.scalars(select(User)).all()}
    profiles_by_id = {p.id: p.user_id for p in db.scalars(select(SpecialistProfile)).all()}
    active_assignments = {
        a.case_id: profiles_by_id.get(a.specialist_id)
        for a in db.scalars(select(SpecialistAssignment).where(SpecialistAssignment.status == "active")).all()
    }
    return [
        AdminCaseOut(
            id=c.id,
            case_ref=c.case_ref,
            service_type=c.service_type,
            status=c.status,
            clinical_question=c.clinical_question,
            user_email=users_by_id.get(c.user_id, ""),
            created_at=c.created_at,
            assigned_specialist_user_id=active_assignments.get(c.id),
        )
        for c in cases
    ]


@router.post("/specialists/{specialist_user_id}/verification")
def verify_specialist(specialist_user_id: uuid.UUID, body: SpecialistVerifyIn,
                      actor: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    profile = db.scalar(select(SpecialistProfile).where(SpecialistProfile.user_id == specialist_user_id))
    if profile is None:
        raise AppError("not_found", "Specialist profile not found.", 404)
    status = {"verify": "verified", "reject": "rejected", "suspend": "suspended"}[body.action]
    profile.verification_status = status
    profile.verified_at = utcnow() if status == "verified" else None
    profile.verified_by_id = actor.id
    record_audit(db, action=f"specialist.{body.action}", actor_user_id=actor.id,
                 entity_type="specialist_profile", entity_id=str(profile.id))
    db.commit()
    return {"verification_status": status}


@router.post("/cases/{case_id}/assign")
def assign(case_id: uuid.UUID, body: AssignIn,
           actor: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    case = db.get(Case, case_id)
    if case is None:
        raise AppError("not_found", "Case not found.", 404)
    assignment = assign_case(db, actor, case, body.specialist_user_id)
    db.commit()
    return {"assignment_id": str(assignment.id), "case_status": case.status}


@router.post("/config/paid-opinion-price")
def set_paid_price(body: ConfigIn, actor: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    config_svc.set_price(db, actor, body.amount_minor, body.currency.upper(), body.unit)
    db.commit()
    return {"amount_minor": body.amount_minor, "currency": body.currency.upper(), "unit": body.unit}


@router.get("/stats")
def stats(actor: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    case_count = db.scalar(select(func.count()).select_from(Case)) or 0
    queue_count = db.scalar(select(func.count()).select_from(Case).where(Case.status == "SPECIALIST_QUEUE")) or 0
    active_assignments = db.scalar(
        select(func.count()).select_from(SpecialistAssignment).where(SpecialistAssignment.status == "active")
    ) or 0
    return {"cases": case_count, "specialist_queue": queue_count, "active_assignments": active_assignments}
