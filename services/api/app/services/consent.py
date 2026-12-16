"""Consent notices (versioned) and the append-only consent log.

Notice texts are DRAFTS pending legal/privacy review. Bump `version` whenever wording changes;
existing consents then stop counting until the user re-consents.
"""
import uuid

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.time import utcnow
from app.models.consent import ConsentRecord
from app.models.user import User
from app.services.audit import record_audit

NOTICES: dict[str, dict] = {
    "image_processing": {
        "version": "draft-1",
        "required": True,
        "title": "Image upload and AI processing",
        "text": (
            "I agree that my uploaded images and details may be stored securely and processed to produce "
            "AI-generated preliminary information. I understand this is not a diagnosis and does not replace "
            "professional medical advice. [Draft wording, pending legal review.]"
        ),
    },
    "specialist_review": {
        "version": "draft-1",
        "required": True,
        "title": "Sharing my case with a specialist",
        "text": (
            "I agree that my images, clinical question and contact details may be stored securely and shown to a "
            "verified specialist who will review my case. I understand the specialist's opinion is based only on "
            "what I submit and does not replace an in-person examination. [Draft wording, pending legal review.]"
        ),
    },
    "whatsapp_communication": {
        "version": "draft-1",
        "required": False,
        "title": "WhatsApp messages about my case",
        "text": "I agree to receive WhatsApp messages about my case, such as a link to my report. [Draft wording, pending legal review.]",
    },
    "research_use": {
        "version": "draft-1",
        "required": False,
        "title": "Research and model improvement (optional)",
        "text": "I agree that my de-identified images may be used for approved research. [Draft wording, pending legal review.]",
    },
}


def _check_purpose(purpose: str) -> dict:
    if purpose not in NOTICES:
        raise AppError("unknown_purpose", "Unknown consent purpose.", 422)
    return NOTICES[purpose]


def record_consent(db: Session, user: User, purpose: str) -> ConsentRecord:
    notice = _check_purpose(purpose)
    rec = ConsentRecord(user_id=user.id, purpose=purpose, notice_version=notice["version"])
    db.add(rec)
    db.flush()
    record_audit(db, action="consent.granted", actor_user_id=user.id, entity_type="consent", entity_id=str(rec.id),
                 details={"purpose": purpose, "notice_version": notice["version"]})
    return rec


def withdraw_consent(db: Session, user: User, purpose: str) -> int:
    _check_purpose(purpose)
    result = db.execute(
        update(ConsentRecord)
        .where(ConsentRecord.user_id == user.id, ConsentRecord.purpose == purpose, ConsentRecord.withdrawn_at.is_(None))
        .values(withdrawn_at=utcnow())
    )
    record_audit(db, action="consent.withdrawn", actor_user_id=user.id, entity_type="user", entity_id=str(user.id),
                 details={"purpose": purpose})
    return result.rowcount or 0


def has_valid_consent(db: Session, user_id: uuid.UUID, purpose: str) -> bool:
    """True if the user currently consents under the CURRENT notice version. Use this before upload/processing."""
    notice = _check_purpose(purpose)
    return (
        db.scalar(
            select(ConsentRecord.id).where(
                ConsentRecord.user_id == user_id,
                ConsentRecord.purpose == purpose,
                ConsentRecord.notice_version == notice["version"],
                ConsentRecord.withdrawn_at.is_(None),
            ).limit(1)
        )
        is not None
    )


def consent_status(db: Session, user: User) -> list[dict]:
    return [
        {"purpose": p, "granted": has_valid_consent(db, user.id, p), "required": n["required"], "current_version": n["version"]}
        for p, n in NOTICES.items()
    ]
