"""Case state machine. Only the FREE flow is defined; the paid flow is added in Phase 5."""
from app.core.errors import AppError
from app.models.case import Case
from app.models.enums import CaseStatus as S, ServiceType

FREE_TRANSITIONS: dict[str, set[str]] = {
    S.DRAFT: {S.UPLOADED},
    S.UPLOADED: {S.AI_PROCESSING},
    S.AI_PROCESSING: {S.AI_COMPLETED, S.AI_FAILED},
    S.AI_FAILED: {S.AI_PROCESSING},
    S.AI_COMPLETED: set(),
}


PAID_TRANSITIONS: dict[str, set[str]] = {
    S.DRAFT: {S.UPLOADED, S.CANCELLED},
    S.UPLOADED: {S.PAYMENT_PENDING, S.CANCELLED},
    S.PAYMENT_PENDING: {S.PAYMENT_CONFIRMED, S.PAYMENT_FAILED, S.CANCELLED, S.EXPIRED},
    S.PAYMENT_FAILED: {S.PAYMENT_PENDING, S.PAYMENT_CONFIRMED, S.CANCELLED, S.EXPIRED},
    S.PAYMENT_CONFIRMED: {S.SPECIALIST_QUEUE, S.REFUNDED},
    S.SPECIALIST_QUEUE: {S.ASSIGNED, S.REFUNDED},
    S.ASSIGNED: {S.IN_REVIEW, S.SPECIALIST_QUEUE, S.REFUNDED},
    S.IN_REVIEW: {S.AWAITING_INFORMATION, S.COMPLETED},
    S.AWAITING_INFORMATION: {S.IN_REVIEW},
    S.COMPLETED: {S.CLOSED},
}


def transition(case: Case, to: str) -> None:
    if case.status == to:
        return
    table = FREE_TRANSITIONS if case.service_type == ServiceType.FREE else PAID_TRANSITIONS
    if to not in table.get(case.status, set()):
        raise AppError("invalid_state", f"This case cannot move from {case.status} to {to}.", 409)
    case.status = to
