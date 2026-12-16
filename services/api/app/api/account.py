from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import csrf_protect, get_current_user
from app.core.time import utcnow
from app.db.session import get_db
from app.models.user import User
from app.services.audit import record_audit

router = APIRouter(prefix="/me", tags=["account"], dependencies=[Depends(csrf_protect)])


@router.post("/deletion-request", status_code=202)
def request_deletion(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Records the request and an audit event. Actual erasure follows the retention policy (Phase 7 admin workflow)."""
    if user.deletion_requested_at is None:
        user.deletion_requested_at = utcnow()
        record_audit(db, action="account.deletion_requested", actor_user_id=user.id, entity_type="user", entity_id=str(user.id))
        db.commit()
    return {"message": "Your deletion request has been recorded and will be reviewed."}
