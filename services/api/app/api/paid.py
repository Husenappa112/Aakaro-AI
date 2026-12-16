import json
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.cases import case_out
from app.api.deps import csrf_protect, get_current_user
from app.core.config import get_settings
from app.core.errors import AppError
from app.db.session import get_db
from app.integrations.payments import PaymentProvider, SandboxProvider, WebhookEvent, get_payment_provider
from app.models.case import Case
from app.models.payment import Payment
from app.models.user import User
from app.schemas.cases import CaseOut
from app.schemas.paid import CheckoutOut, OfferOut, PaidCaseIn, SimulateIn
from app.services import cases as case_svc
from app.services import config as config_svc
from app.services import payments as pay_svc

router = APIRouter(prefix="/paid", tags=["paid"], dependencies=[Depends(csrf_protect)])


@router.get("/offer", response_model=OfferOut)
def offer(db: Session = Depends(get_db)):
    price = config_svc.get_price(db)
    if price is None:
        return OfferOut(available=False)
    return OfferOut(available=True, amount_minor=price["amount_minor"], currency=price["currency"], unit=price["unit"],
                    response_time_text=config_svc.get_value(db, config_svc.RESPONSE_TIME_KEY))


@router.post("/cases", status_code=201, response_model=CaseOut)
def create_case(body: PaidCaseIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if config_svc.get_price(db) is None:
        raise AppError("price_not_configured", "The specialist opinion is not available yet.", 503)
    case = case_svc.create_paid_case(db, user, whatsapp=body.whatsapp_number, email=body.email,
                                     question=body.clinical_question, client_request_id=body.client_request_id)
    db.commit()
    return case_out(db, case)


@router.post("/cases/{case_id}/checkout", response_model=CheckoutOut)
def checkout(case_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db),
             provider: PaymentProvider = Depends(get_payment_provider)):
    case = case_svc.get_owned_case(db, user, case_id)
    pay = pay_svc.create_checkout(db, user, case, provider)
    db.commit()
    return CheckoutOut(payment_id=pay.id, provider=pay.provider, order_id=pay.provider_order_id,
                       amount_minor=pay.amount_minor, currency=pay.currency, status=pay.status,
                       client_payload=provider.checkout_payload(pay.provider_order_id or ""))


@router.post("/cases/{case_id}/cancel", response_model=CaseOut)
def cancel(case_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    case = case_svc.get_owned_case(db, user, case_id)
    pay_svc.cancel_case(db, user, case)
    db.commit()
    return case_out(db, case)


@router.post("/dev/simulate-payment")
def simulate_payment(body: SimulateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db),
                     provider: PaymentProvider = Depends(get_payment_provider)):
    """DEVELOPMENT ONLY. Sends a correctly signed sandbox webhook through the normal verification path."""
    if get_settings().app_env != "development" or not isinstance(provider, SandboxProvider):
        raise AppError("not_found", "Not found.", 404)
    pay = db.scalar(select(Payment).where(Payment.provider == provider.name, Payment.provider_order_id == body.order_id))
    case = db.get(Case, pay.case_id) if pay else None
    if pay is None or case is None or case.user_id != user.id:
        raise AppError("not_found", "Order not found.", 404)
    raw = json.dumps({"event_id": uuid.uuid4().hex, "event_type": f"sandbox.{body.outcome}", "order_id": body.order_id,
                      "status": body.outcome, "amount_minor": pay.amount_minor, "currency": pay.currency}).encode()
    ev = provider.parse_webhook({"x-sandbox-signature": provider.sign(raw)}, raw)
    if ev is None:
        raise AppError("sandbox_secret_missing", "Set PAYMENT_WEBHOOK_SECRET in .env to use the sandbox.", 503)
    result = pay_svc.handle_event(db, provider.name, ev)
    db.commit()
    return {"result": result}
