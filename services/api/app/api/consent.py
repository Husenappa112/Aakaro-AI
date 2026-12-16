from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import csrf_protect, get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.consent import ConsentIn
from app.services import consent as svc

router = APIRouter(prefix="/consent", tags=["consent"], dependencies=[Depends(csrf_protect)])


@router.get("/notices")
def notices():
    return [{"purpose": p, **n} for p, n in svc.NOTICES.items()]


@router.get("/me")
def my_consents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.consent_status(db, user)


@router.post("", status_code=201)
def grant(body: ConsentIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rec = svc.record_consent(db, user, body.purpose)
    db.commit()
    return {"purpose": rec.purpose, "notice_version": rec.notice_version}


@router.post("/withdraw")
def withdraw(body: ConsentIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = svc.withdraw_consent(db, user, body.purpose)
    db.commit()
    return {"purpose": body.purpose, "withdrawn": n}
