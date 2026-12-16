"""Paid-case payment logic. Only a VERIFIED webhook event (or a provider status lookup during reconciliation)
can confirm payment. Browser redirects and frontend messages are never trusted."""
import hashlib
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.time import aware, utcnow
from app.integrations.payments import PaymentProvider, WebhookEvent
from app.models.case import Case
from app.models.enums import CaseStatus as S, ServiceType
from app.models.payment import Payment, PaymentEvent
from app.models.user import User
from app.services import cases as case_svc
from app.services import config as config_svc
from app.services.audit import record_audit
from app.services.case_state import transition

ACTIVE = ("created", "pending")


def quote(db: Session, n_images: int) -> tuple[int, str, dict]:
    price = config_svc.get_price(db)
    if price is None:
        raise AppError("price_not_configured", "The specialist opinion is not available yet.", 503)
    n = n_images if price["unit"] == "image" else 1
    return price["amount_minor"] * n, price["currency"], price


def _active_payment(db: Session, case: Case) -> Payment | None:
    return db.scalar(select(Payment).where(Payment.case_id == case.id, Payment.status.in_(ACTIVE))
                     .order_by(Payment.created_at.desc()).limit(1))


def create_checkout(db: Session, user: User, case: Case, provider: PaymentProvider) -> Payment:
    if case.service_type != ServiceType.PAID:
        raise AppError("wrong_service", "This is not a paid case.", 409)
    case_svc._require_consent(db, user, ServiceType.PAID)
    if case.status == S.PAYMENT_PENDING:
        existing = _active_payment(db, case)
        if existing:
            return existing  # idempotent: one live order per case
    if case.status not in (S.UPLOADED, S.PAYMENT_FAILED):
        raise AppError("invalid_state", "Upload at least one image before paying.", 409)
    images = case_svc.active_images(db, case)
    if not images or not (case.contact_whatsapp and case.contact_email and case.clinical_question):
        raise AppError("incomplete_case", "Add your contact details, question and at least one image first.", 409)
    amount, currency, _ = quote(db, len(images))
    attempts = db.scalar(select(func.count()).select_from(Payment).where(Payment.case_id == case.id)) or 0
    ids = ",".join(sorted(str(i.id) for i in images))
    key = hashlib.sha256(f"{case.id}|{ids}|{attempts}".encode()).hexdigest()
    pay = Payment(case_id=case.id, provider=provider.name, idempotency_key=key, amount_minor=amount,
                  currency=currency, status="created")
    db.add(pay)
    db.flush()
    try:
        order = provider.create_order(amount_minor=amount, currency=currency, receipt=case.case_ref, idempotency_key=key)
    except Exception:
        pay.status = "failed"
        record_audit(db, action="payment.order_failed", actor_user_id=user.id, entity_type="case", entity_id=str(case.id))
        db.commit()
        raise AppError("payment_provider_error", "We could not start the payment. Please try again.", 502)
    pay.provider_order_id, pay.status = order.order_id, "pending"
    transition(case, S.PAYMENT_PENDING)
    record_audit(db, action="payment.order_created", actor_user_id=user.id, entity_type="case", entity_id=str(case.id),
                 details={"payment_id": str(pay.id), "amount_minor": amount, "currency": currency})
    return pay


def _on_paid(db: Session, pay: Payment, case: Case) -> None:
    if pay.status in ("paid", "refund_pending", "refunded"):
        return
    other_paid = db.scalar(select(Payment.id).where(Payment.case_id == case.id, Payment.id != pay.id, Payment.status == "paid"))
    pay.paid_at = utcnow()
    if other_paid or case.status not in (S.PAYMENT_PENDING, S.PAYMENT_FAILED):
        pay.status = "refund_pending"  # duplicate or late payment: money taken but case cannot use it
        record_audit(db, action="payment.needs_refund", entity_type="case", entity_id=str(case.id),
                     details={"payment_id": str(pay.id), "case_status": case.status})
        return
    pay.status = "paid"
    transition(case, S.PAYMENT_CONFIRMED)
    transition(case, S.SPECIALIST_QUEUE)
    record_audit(db, action="payment.confirmed", entity_type="case", entity_id=str(case.id), details={"payment_id": str(pay.id)})


def _on_failed(db: Session, pay: Payment, case: Case) -> None:
    if pay.status in ACTIVE:
        pay.status = "failed"
        if case.status == S.PAYMENT_PENDING:
            transition(case, S.PAYMENT_FAILED)
        record_audit(db, action="payment.failed", entity_type="case", entity_id=str(case.id), details={"payment_id": str(pay.id)})


def _on_refunded(db: Session, pay: Payment, case: Case) -> None:
    pay.status = "refunded"
    if case.status in (S.PAYMENT_CONFIRMED, S.SPECIALIST_QUEUE, S.ASSIGNED):
        transition(case, S.REFUNDED)
    record_audit(db, action="payment.refunded", entity_type="case", entity_id=str(case.id),
                 details={"payment_id": str(pay.id), "case_status": case.status})


def handle_event(db: Session, provider_name: str, ev: WebhookEvent) -> str:
    """Apply a VERIFIED provider event once. Returns processed | duplicate | ignored | rejected."""
    if db.scalar(select(PaymentEvent.id).where(PaymentEvent.provider == provider_name,
                                               PaymentEvent.provider_event_id == ev.event_id)):
        return "duplicate"
    pay = db.scalar(select(Payment).where(Payment.provider == provider_name, Payment.provider_order_id == ev.order_id))
    db.add(PaymentEvent(  # whitelisted fields only: no raw payloads, no card data
        payment_id=pay.id if pay else None, provider=provider_name, provider_event_id=ev.event_id,
        event_type=ev.event_type, signature_valid=True, processed_at=utcnow(),
        payload={"order_id": ev.order_id, "status": ev.status, "amount_minor": ev.amount_minor, "currency": ev.currency},
    ))
    if pay is None:
        record_audit(db, action="payment.unknown_order", details={"provider": provider_name})
        return "ignored"
    case = db.get(Case, pay.case_id)
    if ev.amount_minor != pay.amount_minor or ev.currency != pay.currency:
        record_audit(db, action="payment.amount_mismatch", entity_type="case", entity_id=str(case.id),
                     details={"payment_id": str(pay.id)})
        return "rejected"
    {"paid": _on_paid, "failed": _on_failed, "refunded": _on_refunded}.get(ev.status, lambda *a: None)(db, pay, case)
    return "processed"


def cancel_case(db: Session, user: User, case: Case) -> None:
    if case.status not in (S.DRAFT, S.UPLOADED, S.PAYMENT_PENDING, S.PAYMENT_FAILED):
        raise AppError("invalid_state", "This case can no longer be cancelled.", 409)
    for pay in db.scalars(select(Payment).where(Payment.case_id == case.id, Payment.status.in_(ACTIVE))):
        pay.status = "cancelled"
    transition(case, S.CANCELLED)
    record_audit(db, action="case.cancelled", actor_user_id=user.id, entity_type="case", entity_id=str(case.id))


def expire_stale(db: Session, minutes: int) -> int:
    """Expire unpaid orders older than `minutes`. To be run periodically by the worker (Phase 9)."""
    cutoff = utcnow() - timedelta(minutes=minutes)
    n = 0
    for pay in db.scalars(select(Payment).where(Payment.status.in_(ACTIVE))):
        if aware(pay.created_at) < cutoff:
            pay.status = "cancelled"
            case = db.get(Case, pay.case_id)
            if case.status in (S.PAYMENT_PENDING, S.PAYMENT_FAILED):
                transition(case, S.EXPIRED)
            record_audit(db, action="payment.expired", entity_type="case", entity_id=str(case.id))
            n += 1
    return n


def reconcile_pending(db: Session, provider: PaymentProvider, minutes: int) -> int:
    """Ask the provider about orders still pending after `minutes` and apply the answer through the same handler."""
    cutoff = utcnow() - timedelta(minutes=minutes)
    n = 0
    for pay in list(db.scalars(select(Payment).where(Payment.status == "pending", Payment.provider == provider.name))):
        if aware(pay.created_at) >= cutoff or not pay.provider_order_id:
            continue
        status = provider.fetch_order_status(pay.provider_order_id)
        if status in ("paid", "failed"):
            ev = WebhookEvent(f"reconcile:{pay.provider_order_id}:{status}", "reconciliation", pay.provider_order_id,
                              status, pay.amount_minor, pay.currency)
            if handle_event(db, provider.name, ev) == "processed":
                n += 1
    return n
