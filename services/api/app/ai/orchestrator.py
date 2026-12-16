"""Runs one AI processing job: load images -> call adapters -> validate -> reconcile -> safety -> store.
Called from a background task today; will move to the queue worker (services/worker) later."""
import logging
import time

from pydantic import ValidationError

from app.ai.prompts import PROMPT_HASH, PROMPT_TEXT
from app.ai.reconcile import reconcile
from app.ai.registry import get_adapters
from app.ai.safety import apply_safety
from app.ai.schemas import ImageInput, ProviderFinding
from app.core.time import utcnow
from app.integrations.storage import ObjectStorage
from app.models.ai import AiFinalResult, AiProcessingRun, AiProviderResponse
from app.models.case import Case, CaseImage
from app.models.enums import CaseStatus
from app.services.audit import record_audit
from app.services.case_state import transition
from app.services.cases import usable_images

log = logging.getLogger(__name__)


def _fail(db, run: AiProcessingRun, case: Case, code: str) -> None:
    run.status, run.error_code, run.finished_at = "failed", code, utcnow()
    transition(case, CaseStatus.AI_FAILED)
    record_audit(db, action="ai.run_failed", entity_type="case", entity_id=str(case.id), details={"error_code": code})
    db.commit()


def run_analysis(session_factory, storage: ObjectStorage, run_id) -> None:
    with session_factory() as db:
        run = db.get(AiProcessingRun, run_id)
        if run is None or run.status != "queued":
            return  # already handled: duplicate jobs are ignored
        case = db.get(Case, run.case_id)
        run.status, run.started_at = "running", utcnow()
        db.commit()
        try:
            adapters = get_adapters()
            if not adapters:
                return _fail(db, run, case, "no_provider_configured")
            inputs = [
                ImageInput(img.modality, img.content_type, storage.get(img.storage_key)) for img in usable_images(db, case)
            ]
            findings: list[ProviderFinding] = []
            for ad in adapters:
                t0 = time.monotonic()
                status, parsed, error, structured = "completed", False, None, None
                try:
                    raw = ad.analyze(inputs, PROMPT_TEXT)
                    finding = ProviderFinding.model_validate(raw)
                    findings.append(finding)
                    parsed, structured = True, finding.model_dump()
                except ValidationError:
                    status, error = "invalid_response", "schema_validation_failed"
                except Exception as exc:  # isolate one provider's failure; never log image data
                    status, error = "failed", type(exc).__name__
                db.add(AiProviderResponse(
                    run_id=run.id, provider=ad.name, model_version=ad.model_version, prompt_hash=PROMPT_HASH,
                    status=status, latency_ms=int((time.monotonic() - t0) * 1000), parsed_ok=parsed,
                    structured_response=structured, error_code=error,
                ))
                run.is_mock = run.is_mock or ad.is_mock
                db.commit()
            if not findings:
                return _fail(db, run, case, "all_providers_failed")
            final = apply_safety(reconcile(findings))
            db.add(AiFinalResult(
                case_id=case.id, run_id=run.id, is_mock=run.is_mock, observations=final.observations,
                considerations=final.considerations, limitations=final.limitations, next_steps=final.next_steps,
                urgency_flag=final.urgency_flag, safety_checks=final.safety_checks,
            ))
            run.status, run.finished_at = "completed", utcnow()
            transition(case, CaseStatus.AI_COMPLETED)
            record_audit(db, action="ai.run_completed", entity_type="case", entity_id=str(case.id))
            db.commit()
        except Exception:
            log.exception("ai_run_crashed")
            db.rollback()
            run = db.get(AiProcessingRun, run_id)
            case = db.get(Case, run.case_id)
            _fail(db, run, case, "internal_error")
