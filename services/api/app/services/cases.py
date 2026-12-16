import hashlib
import os
import secrets
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.prompts import PIPELINE_VERSION, PROMPT_VERSION
from app.core.config import get_settings
from app.core.errors import AppError
from app.integrations.scanner import MalwareScanner
from app.integrations.storage import ObjectStorage
from app.models.ai import AiProcessingRun
from app.models.case import Case, CaseImage, ImageMetadata
from app.models.enums import IMAGE_MODALITIES, CaseStatus, ServiceType
from app.models.user import User
from app.services import consent as consent_svc
from app.services.audit import record_audit
from app.services.case_state import transition
from app.services.images import validate_image

PURPOSE = "image_processing"
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no look-alike characters


PURPOSE_FOR = {ServiceType.FREE: PURPOSE, ServiceType.PAID: "specialist_review"}


def _require_consent(db: Session, user: User, service_type: str = ServiceType.FREE) -> None:
    if not consent_svc.has_valid_consent(db, user.id, PURPOSE_FOR[service_type]):
        raise AppError("consent_required", "Please give consent before uploading or processing images.", 403)


def get_owned_case(db: Session, user: User, case_id: uuid.UUID) -> Case:
    case = db.get(Case, case_id)
    if case is None or case.user_id != user.id:  # 404 for other people's cases (no existence leak)
        raise AppError("not_found", "Case not found.", 404)
    return case


def create_free_case(db: Session, user: User, client_request_id: str | None) -> Case:
    _require_consent(db, user)
    if client_request_id:
        existing = db.scalar(select(Case).where(Case.user_id == user.id, Case.client_request_id == client_request_id))
        if existing:
            return existing
    case = Case(
        case_ref="AK-" + "".join(secrets.choice(_ALPHABET) for _ in range(8)),
        user_id=user.id, service_type=ServiceType.FREE, status=CaseStatus.DRAFT, client_request_id=client_request_id,
    )
    db.add(case)
    db.flush()
    record_audit(db, action="case.created", actor_user_id=user.id, entity_type="case", entity_id=str(case.id),
                 details={"service": "free"})
    return case


def create_paid_case(db: Session, user: User, *, whatsapp: str, email: str, question: str,
                     client_request_id: str | None) -> Case:
    _require_consent(db, user, ServiceType.PAID)
    if client_request_id:
        existing = db.scalar(select(Case).where(Case.user_id == user.id, Case.client_request_id == client_request_id))
        if existing:
            return existing
    case = Case(
        case_ref="AK-" + "".join(secrets.choice(_ALPHABET) for _ in range(8)), user_id=user.id,
        service_type=ServiceType.PAID, status=CaseStatus.DRAFT, client_request_id=client_request_id,
        contact_whatsapp=whatsapp, contact_email=email.strip().lower(), clinical_question=question.strip(),
    )
    db.add(case)
    db.flush()
    record_audit(db, action="case.created", actor_user_id=user.id, entity_type="case", entity_id=str(case.id),
                 details={"service": "paid"})
    return case


def active_images(db: Session, case: Case) -> list[CaseImage]:
    return list(db.scalars(select(CaseImage).where(CaseImage.case_id == case.id, CaseImage.deleted_at.is_(None))
                           .order_by(CaseImage.created_at)))


def usable_images(db: Session, case: Case) -> list[CaseImage]:
    """Images good enough to analyse: acceptable quality, and malware-scanned clean (pending allowed only in dev)."""
    ok_scan = {"clean"} if get_settings().scan_enforced else {"clean", "pending"}
    return [i for i in active_images(db, case) if i.quality_status == "ok" and i.scan_status in ok_scan]


def add_image(db: Session, storage: ObjectStorage, scanner: MalwareScanner, user: User, case: Case,
              filename: str, data: bytes, modality: str) -> tuple[CaseImage, bool]:
    _require_consent(db, user, case.service_type)
    if modality not in IMAGE_MODALITIES:
        raise AppError("invalid_modality", f"modality must be one of: {', '.join(IMAGE_MODALITIES)}.", 422)
    if case.status not in (CaseStatus.DRAFT, CaseStatus.UPLOADED):
        raise AppError("case_locked", "Images can no longer be added to this case.", 409)
    digest = hashlib.sha256(data).hexdigest()
    dup = db.scalar(select(CaseImage).where(CaseImage.case_id == case.id, CaseImage.sha256 == digest,
                                            CaseImage.deleted_at.is_(None)))
    if dup:
        return dup, False  # same file again: idempotent
    if len(active_images(db, case)) >= get_settings().max_images_per_case:
        raise AppError("too_many_images", "This case already has the maximum number of images.", 422)
    v = validate_image(data)
    scan = scanner.scan(data)
    if scan == "infected":
        record_audit(db, action="image.rejected_malware", actor_user_id=user.id, entity_type="case", entity_id=str(case.id))
        db.commit()
        raise AppError("malware_detected", "This file was rejected by the security scan.", 422)
    key = f"cases/{case.id}/{uuid.uuid4().hex}.{v.ext}"
    storage.put(key, data, v.content_type)
    img = CaseImage(
        case_id=case.id, storage_key=key, original_filename=os.path.basename(filename or "image")[:255] or "image",
        content_type=v.content_type, size_bytes=len(data), sha256=digest, modality=modality,
        quality_status=v.quality_status, scan_status=scan,
    )
    db.add(img)
    db.flush()
    db.add(ImageMetadata(image_id=img.id, width=v.width, height=v.height, image_format=v.image_format,
                         quality_score=v.quality_score, quality_notes=v.quality_notes, exif_stripped=False,
                         extra={"has_exif": v.has_exif}))
    transition(case, CaseStatus.UPLOADED)
    record_audit(db, action="image.uploaded", actor_user_id=user.id, entity_type="case", entity_id=str(case.id),
                 details={"image_id": str(img.id), "modality": modality})
    return img, True


def request_analysis(db: Session, user: User, case: Case) -> AiProcessingRun | None:
    """Returns a NEW queued run, or None when nothing needs to run (already processing/completed)."""
    _require_consent(db, user)
    if case.service_type != ServiceType.FREE:
        raise AppError("wrong_service", "Only free cases can be analysed here.", 409)
    if case.status in (CaseStatus.AI_PROCESSING, CaseStatus.AI_COMPLETED):
        return None
    if case.status != CaseStatus.UPLOADED and case.status != CaseStatus.AI_FAILED:
        raise AppError("no_images", "Upload at least one image first.", 409)
    images = usable_images(db, case)
    if not images:
        raise AppError("no_usable_images",
                       "None of your images can be analysed. They may be unclear, too small, or not yet security-checked. "
                       "Please upload a clearer image.", 422)
    failed = db.scalar(select(func.count()).select_from(AiProcessingRun)
                       .where(AiProcessingRun.case_id == case.id, AiProcessingRun.status == "failed")) or 0
    ids = ",".join(sorted(str(i.id) for i in images))
    key = hashlib.sha256(f"{ids}|{PIPELINE_VERSION}|{failed}".encode()).hexdigest()
    run = AiProcessingRun(case_id=case.id, idempotency_key=key, status="queued", is_mock=False,
                          pipeline_version=PIPELINE_VERSION, prompt_version=PROMPT_VERSION)
    db.add(run)
    transition(case, CaseStatus.AI_PROCESSING)
    db.flush()
    record_audit(db, action="ai.analysis_requested", actor_user_id=user.id, entity_type="case", entity_id=str(case.id))
    return run
