import uuid
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import csrf_protect, get_current_user
from app.db.session import get_db
from app.models.notification import Notification
from app.models.user import User
from app.services.notifications import mark_delivered

router = APIRouter(prefix="/notifications", tags=["notifications"], dependencies=[Depends(csrf_protect)])


@router.get("")
def notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(100)
    ).all()
    return [
        {
            "id": str(r.id),
            "case_id": str(r.case_id) if r.case_id else None,
            "event_type": r.event_type,
            "channel": r.channel,
            "status": r.status,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/{notification_id}/delivered")
def acknowledge(notification_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = mark_delivered(db, user.id, notification_id)
    db.commit()
    return {"id": str(row.id), "status": row.status}
