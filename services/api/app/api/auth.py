from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import csrf_protect, get_current_user
from app.core.config import get_settings
from app.core.ratelimit import rate_limit
from app.db.session import get_db
from app.integrations.email import EmailSender, get_email_sender
from app.models.user import User
from app.schemas.auth import LoginIn, RegisterIn, ResetConfirmIn, ResetRequestIn, UserOut
from app.services import auth as svc
from app.services.audit import record_audit

router = APIRouter(prefix="/auth", tags=["auth"], dependencies=[Depends(csrf_protect)])


def _set_cookie(response: Response, token: str) -> None:
    s = get_settings()
    response.set_cookie(
        s.session_cookie_name, token, max_age=s.session_ttl_hours * 3600,
        httponly=True, secure=s.cookie_secure, samesite="lax", path="/",
    )


@router.post("/register", status_code=201, response_model=UserOut, dependencies=[Depends(rate_limit("register", 10, 3600))])
def register(body: RegisterIn, request: Request, response: Response, db: Session = Depends(get_db)):
    user = svc.register_user(db, email=body.email, password=body.password, full_name=body.full_name,
                             whatsapp_number=body.whatsapp_number)
    token = svc.create_session(db, user, request.headers.get("user-agent"))
    db.commit()
    _set_cookie(response, token)
    return UserOut.from_user(user)


@router.post("/login", response_model=UserOut, dependencies=[Depends(rate_limit("login", 10, 60))])
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    user = svc.authenticate(db, email=body.email, password=body.password)
    token = svc.create_session(db, user, request.headers.get("user-agent"))
    db.commit()
    _set_cookie(response, token)
    return UserOut.from_user(user)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    s = get_settings()
    token = request.cookies.get(s.session_cookie_name)
    if token:
        svc.revoke_session(db, token)
        db.commit()
    response.delete_cookie(s.session_cookie_name, path="/")


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return UserOut.from_user(user)


@router.post("/password-reset/request", status_code=202, dependencies=[Depends(rate_limit("reset_request", 5, 3600))])
def password_reset_request(body: ResetRequestIn, db: Session = Depends(get_db), sender: EmailSender = Depends(get_email_sender)):
    svc.request_password_reset(db, email=body.email, sender=sender)
    return {"message": "If that email is registered, a reset link has been sent."}


@router.post("/password-reset/confirm", dependencies=[Depends(rate_limit("reset_confirm", 10, 3600))])
def password_reset_confirm(body: ResetConfirmIn, db: Session = Depends(get_db)):
    svc.confirm_password_reset(db, token=body.token, new_password=body.new_password)
    return {"message": "Password updated. Please sign in."}
