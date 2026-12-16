import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.time import utcnow
from app.models.notification import Notification


def queue_notification(db: Session, user_id, case_id, channel: str, event_type: str) -> Notification:
    is_in_app = channel == "in_app"
    notification = Notification(
        user_id=user_id,
        case_id=case_id,
        channel=channel,
        event_type=event_type,
        status="sent" if is_in_app else "pending",
        attempts=1 if is_in_app else 0,
        sent_at=utcnow() if is_in_app else None,
    )
    db.add(notification)
    return notification


def mark_delivered(db: Session, user_id: uuid.UUID, notification_id: uuid.UUID) -> Notification:
    notification = db.scalar(
        select(Notification).where(Notification.id == notification_id, Notification.user_id == user_id)
    )
    if notification is None:
        raise AppError("not_found", "Notification not found.", 404)
    notification.status = "delivered"
    if notification.sent_at is None:
        notification.sent_at = utcnow()
    return notification
