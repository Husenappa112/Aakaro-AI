import uuid
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.case import Case, CaseImage
from app.models.enums import CaseStatus
from app.models.specialist import SpecialistAssignment, SpecialistOpinion
from app.models.user import SpecialistProfile, User
from app.services.audit import record_audit
from app.services.case_state import transition
from app.services.notifications import queue_notification


def verified_profile(db: Session, user: User) -> SpecialistProfile:
    profile = db.scalar(select(SpecialistProfile).where(SpecialistProfile.user_id == user.id))
    if profile is None or profile.verification_status != "verified":
        raise AppError("specialist_not_verified", "Specialist verification is required.", 403)
    return profile


def assign_case(db: Session, actor: User, case: Case, specialist_user_id: uuid.UUID) -> SpecialistAssignment:
    profile = db.scalar(select(SpecialistProfile).where(SpecialistProfile.user_id == specialist_user_id))
    if profile is None or profile.verification_status != "verified":
        raise AppError("specialist_not_verified", "Choose a verified specialist.", 409)
    existing = db.scalar(
        select(SpecialistAssignment).where(
            SpecialistAssignment.case_id == case.id,
            SpecialistAssignment.status == "active",
        )
    )
    if existing:
        existing.status = "released"
        existing.released_at = datetime.now(tz=timezone.utc)
    assignment = SpecialistAssignment(
        case_id=case.id,
        specialist_id=profile.id,
        assigned_by_id=actor.id,
        status="active",
    )
    db.add(assignment)
    transition(case, CaseStatus.ASSIGNED)
    record_audit(db, action="case.assigned", actor_user_id=actor.id, entity_type="case",
                 entity_id=str(case.id), details={"specialist_user_id": str(specialist_user_id)})
    queue_notification(db, case.user_id, case.id, "whatsapp", "case.assigned")
    return assignment


def owned_assignment(db: Session, user: User, case_id: uuid.UUID) -> tuple[Case, SpecialistAssignment]:
    profile = verified_profile(db, user)
    case = db.get(Case, case_id)
    if case is None:
        raise AppError("not_found", "Case not found.", 404)
    assignment = db.scalar(
        select(SpecialistAssignment).where(
            SpecialistAssignment.case_id == case_id,
            SpecialistAssignment.specialist_id == profile.id,
            SpecialistAssignment.status == "active",
        )
    )
    if assignment is None:
        raise AppError("forbidden", "This case is not assigned to you.", 403)
    return case, assignment


def save_opinion(db: Session, user: User, case_id: uuid.UUID, body) -> SpecialistOpinion:
    case, _ = owned_assignment(db, user, case_id)
    profile = verified_profile(db, user)
    opinion = db.scalar(
        select(SpecialistOpinion).where(
            SpecialistOpinion.case_id == case_id,
            SpecialistOpinion.specialist_id == profile.id,
        ).order_by(SpecialistOpinion.version.desc()).limit(1)
    )
    if opinion is not None and opinion.status == "submitted":
        opinion = SpecialistOpinion(
            case_id=case.id,
            specialist_id=profile.id,
            version=opinion.version + 1,
            status="draft",
        )
        db.add(opinion)
    elif opinion is None:
        opinion = SpecialistOpinion(case_id=case.id, specialist_id=profile.id, status="draft")
        db.add(opinion)
    if opinion.status == "submitted":
        raise AppError("opinion_immutable", "Submitted opinions cannot be edited.", 409)
    for key, value in body.model_dump().items():
        setattr(opinion, key, value)
    if case.status == CaseStatus.ASSIGNED:
        transition(case, CaseStatus.IN_REVIEW)
    record_audit(db, action="opinion.saved", actor_user_id=user.id, entity_type="case",
                 entity_id=str(case.id), details={"version": opinion.version})
    return opinion


def submit_opinion(db: Session, user: User, case_id: uuid.UUID) -> SpecialistOpinion:
    case, _ = owned_assignment(db, user, case_id)
    profile = verified_profile(db, user)
    opinion = db.scalar(
        select(SpecialistOpinion).where(
            SpecialistOpinion.case_id == case_id,
            SpecialistOpinion.specialist_id == profile.id,
            SpecialistOpinion.status == "draft",
        ).order_by(SpecialistOpinion.version.desc()).limit(1)
    )
    if opinion is None or not opinion.provisional_opinion:
        raise AppError("opinion_incomplete", "Save a substantive opinion before submission.", 409)
    opinion.status = "submitted"
    opinion.submitted_at = datetime.now(tz=timezone.utc)
    assignment = db.scalar(
        select(SpecialistAssignment).where(
            SpecialistAssignment.case_id == case_id,
            SpecialistAssignment.status == "active",
        )
    )
    if assignment:
        assignment.status = "completed"
    transition(case, CaseStatus.COMPLETED)
    record_audit(db, action="opinion.submitted", actor_user_id=user.id, entity_type="case",
                 entity_id=str(case.id), details={"opinion_id": str(opinion.id), "version": opinion.version})
    queue_notification(db, case.user_id, case.id, "in_app", "report.completed")
    return opinion
