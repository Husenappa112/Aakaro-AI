"""Runtime configuration stored in the database (system_configuration). Nothing here is a secret."""
import uuid

from sqlalchemy.orm import Session

from app.models.sysconfig import SystemConfiguration
from app.services.audit import record_audit

PRICE_KEY = "paid_opinion_price"  # {"amount_minor": int, "currency": "INR", "unit": "image" | "case"}
RESPONSE_TIME_KEY = "specialist_response_time_text"  # e.g. "within 48 hours" (wording set by the owner)


def get_value(db: Session, key: str):
    row = db.get(SystemConfiguration, key)
    return row.value if row else None


def set_value(db: Session, key: str, value, description: str | None = None, actor_id: uuid.UUID | None = None) -> None:
    row = db.get(SystemConfiguration, key)
    if row is None:
        db.add(SystemConfiguration(key=key, value=value, description=description, updated_by_id=actor_id))
    else:
        row.value, row.updated_by_id = value, actor_id
    record_audit(db, action="config.updated", actor_user_id=actor_id, entity_type="config", entity_id=key)


def get_price(db: Session) -> dict | None:
    v = get_value(db, PRICE_KEY)
    if (isinstance(v, dict) and isinstance(v.get("amount_minor"), int) and v["amount_minor"] > 0
            and isinstance(v.get("currency"), str) and len(v["currency"]) == 3 and v.get("unit") in ("image", "case")):
        return v
    return None  # not configured (or invalid): the paid flow stays unavailable


def set_price(db: Session, actor, amount_minor: int, currency: str, unit: str) -> None:
    set_value(
        db,
        PRICE_KEY,
        {"amount_minor": amount_minor, "currency": currency.upper(), "unit": unit},
        description="Paid specialist opinion price",
        actor_id=actor.id,
    )
