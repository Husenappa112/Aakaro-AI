import logging

from fastapi import APIRouter, Depends, Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.integrations.payments import PaymentProvider, get_payment_provider
from app.services import payments as pay_svc
from app.services.audit import record_audit

log = logging.getLogger(__name__)
router = APIRouter(prefix="/payments", tags=["payments"])  # called by the provider: no cookie/CSRF


@router.post("/webhook/{provider_name}")
async def webhook(provider_name: str, request: Request, db: Session = Depends(get_db),
                  provider: PaymentProvider = Depends(get_payment_provider)):
    if provider_name != provider.name:
        raise AppError("not_found", "Not found.", 404)
    body = await request.body()
    event = provider.parse_webhook(request.headers, body)
    if event is None:
        record_audit(db, action="payment.webhook_rejected", details={"provider": provider.name})  # no payload stored
        db.commit()
        raise AppError("invalid_signature", "Invalid signature.", 400)
    try:
        result = pay_svc.handle_event(db, provider.name, event)
        db.commit()
    except IntegrityError:  # same event delivered concurrently
        db.rollback()
        result = "duplicate"
    return {"result": result}
