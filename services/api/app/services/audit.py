import uuid

from sqlalchemy.orm import Session

from app.core.logging import request_id_ctx
from app.models.audit import AuditEvent


def record_audit(
    db: Session,
    *,
    action: str,
    actor_user_id: uuid.UUID | None = None,
    entity_type: str | None = None,
    entity_id: str | None = None,
    details: dict | None = None,
) -> None:
    """Adds an audit row to the current transaction (caller commits). Keep `details` free of secrets and patient data."""
    rid = request_id_ctx.get()
    db.add(
        AuditEvent(
            actor_user_id=actor_user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            request_id=None if rid == "-" else rid,
            details=details,
        )
    )
