import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.orchestrator import run_analysis
from app.api.deps import csrf_protect, get_current_user
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.ratelimit import rate_limit
from app.db.session import get_db, get_session_factory
from app.integrations.scanner import MalwareScanner, get_scanner
from app.integrations.storage import ObjectStorage, get_storage
from app.models.ai import AiFinalResult, AiProcessingRun, AiProviderResponse
from app.models.case import Case, CaseImage, ImageMetadata
from app.models.payment import Payment
from app.models.user import User
from app.schemas.cases import CaseOut, CreateCaseIn, ImageOut, ResultOut
from app.services import cases as svc
from app.services.audit import record_audit

router = APIRouter(prefix="/cases", tags=["cases"], dependencies=[Depends(csrf_protect)])
DISCLAIMER = "AI-generated information is preliminary and does not replace examination or professional medical advice."
MOCK_NOTICE = "DEVELOPMENT MODE: this is synthetic placeholder text, not an assessment of your image."


def case_out(db: Session, case: Case) -> CaseOut:
    metas = {m.image_id: m for m in db.scalars(select(ImageMetadata).join(CaseImage).where(CaseImage.case_id == case.id))}
    images = [
        ImageOut(id=i.id, modality=i.modality, original_filename=i.original_filename, quality_status=i.quality_status,
                 quality_notes=metas[i.id].quality_notes if i.id in metas else None, scan_status=i.scan_status)
        for i in svc.active_images(db, case)
    ]
    has_result = db.scalar(select(AiFinalResult.id).where(AiFinalResult.case_id == case.id).limit(1)) is not None
    failure = db.scalar(select(AiProcessingRun.error_code).where(AiProcessingRun.case_id == case.id, AiProcessingRun.status == "failed")
                        .order_by(AiProcessingRun.created_at.desc()).limit(1)) if case.status == "AI_FAILED" else None
    pay = db.scalar(select(Payment.status).where(Payment.case_id == case.id).order_by(Payment.created_at.desc()).limit(1))
    return CaseOut(id=case.id, case_ref=case.case_ref, service_type=case.service_type, status=case.status,
                   created_at=case.created_at, images=images, result_available=has_result, failure_code=failure,
                   payment_status=pay)


@router.post("/free", status_code=201, response_model=CaseOut)
def create_free_case(body: CreateCaseIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    case = svc.create_free_case(db, user, body.client_request_id)
    db.commit()
    return case_out(db, case)


@router.get("", response_model=list[CaseOut])
def list_cases(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cases = db.scalars(select(Case).where(Case.user_id == user.id).order_by(Case.created_at.desc()).limit(50))
    return [case_out(db, c) for c in cases]


@router.get("/{case_id}", response_model=CaseOut)
def get_case(case_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return case_out(db, svc.get_owned_case(db, user, case_id))


@router.post("/{case_id}/images", status_code=201, response_model=ImageOut,
             dependencies=[Depends(rate_limit("upload", 30, 60))])
def upload_image(case_id: uuid.UUID, file: UploadFile = File(...), modality: str = Form(...),
                 user: User = Depends(get_current_user), db: Session = Depends(get_db),
                 storage: ObjectStorage = Depends(get_storage), scanner: MalwareScanner = Depends(get_scanner)):
    case = svc.get_owned_case(db, user, case_id)
    limit = get_settings().max_upload_bytes
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise AppError("file_too_large", f"Files must be {limit // (1024 * 1024)} MB or smaller.", 413)
    img, _created = svc.add_image(db, storage, scanner, user, case, file.filename or "image", data, modality)
    db.commit()
    meta = db.scalar(select(ImageMetadata).where(ImageMetadata.image_id == img.id))
    return ImageOut(id=img.id, modality=img.modality, original_filename=img.original_filename,
                    quality_status=img.quality_status, quality_notes=meta.quality_notes if meta else None,
                    scan_status=img.scan_status)


@router.get("/{case_id}/images/{image_id}/file")
def image_file(case_id: uuid.UUID, image_id: uuid.UUID, user: User = Depends(get_current_user),
               db: Session = Depends(get_db), storage: ObjectStorage = Depends(get_storage)):
    case = svc.get_owned_case(db, user, case_id)
    img = db.get(CaseImage, image_id)
    if img is None or img.case_id != case.id or img.deleted_at is not None:
        raise AppError("not_found", "Image not found.", 404)
    record_audit(db, action="image.viewed", actor_user_id=user.id, entity_type="case", entity_id=str(case.id),
                 details={"image_id": str(img.id)})
    db.commit()
    return Response(storage.get(img.storage_key), media_type=img.content_type,
                    headers={"Cache-Control": "private, no-store"})


@router.post("/{case_id}/analyze", status_code=202, dependencies=[Depends(rate_limit("analyze", 10, 60))])
def analyze(case_id: uuid.UUID, background: BackgroundTasks, user: User = Depends(get_current_user),
            db: Session = Depends(get_db), storage: ObjectStorage = Depends(get_storage),
            session_factory=Depends(get_session_factory)):
    case = svc.get_owned_case(db, user, case_id)
    run = svc.request_analysis(db, user, case)
    db.commit()
    if run is not None:
        background.add_task(run_analysis, session_factory, storage, run.id)  # stand-in for the queue worker
    return {"case_status": case.status}


@router.get("/{case_id}/result", response_model=ResultOut)
def result(case_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    case = svc.get_owned_case(db, user, case_id)
    res = db.scalar(select(AiFinalResult).where(AiFinalResult.case_id == case.id).order_by(AiFinalResult.created_at.desc()).limit(1))
    if res is None:
        raise AppError("not_found", "No result yet.", 404)
    providers = [
        {"provider": r.provider, "model_version": r.model_version}
        for r in db.scalars(select(AiProviderResponse).where(AiProviderResponse.run_id == res.run_id, AiProviderResponse.parsed_ok.is_(True)))
    ]
    checks = res.safety_checks or {}
    return ResultOut(
        case_ref=case.case_ref, outcome=checks.get("outcome", "ok"), is_mock=res.is_mock,
        mock_notice=MOCK_NOTICE if res.is_mock else None,
        observations=res.observations or [], considerations=res.considerations or [],
        limitations=res.limitations or [], next_steps=res.next_steps or [], urgency=res.urgency_flag,
        escalation_message=checks.get("escalation_message"), providers=providers,
        processed_at=res.created_at, disclaimer=DISCLAIMER,
    )
