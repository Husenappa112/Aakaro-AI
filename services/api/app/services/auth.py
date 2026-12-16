from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import dummy_verify, hash_password, hash_token, new_token, verify_password
from app.core.time import aware, utcnow
from app.integrations.email import EmailSender
from app.models.enums import Role
from app.models.user import AuthSession, PasswordResetToken, User, UserRole
from app.services.audit import record_audit

INVALID_LOGIN = AppError("invalid_credentials", "Email or password is incorrect.", 401)


def _norm(email: str) -> str:
    return email.strip().lower()


def register_user(db: Session, *, email: str, password: str, full_name: str, whatsapp_number: str | None) -> User:
    email = _norm(email)
    if db.scalar(select(User).where(User.email == email)):
        raise AppError("email_taken", "An account with this email already exists.", 409)
    user = User(email=email, password_hash=hash_password(password), full_name=full_name.strip(), whatsapp_number=whatsapp_number)
    user.roles.append(UserRole(role=Role.PATIENT))  # public registration only ever creates patients
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise AppError("email_taken", "An account with this email already exists.", 409)
    record_audit(db, action="user.registered", actor_user_id=user.id, entity_type="user", entity_id=str(user.id))
    return user


def authenticate(db: Session, *, email: str, password: str) -> User:
    s = get_settings()
    now = utcnow()
    user = db.scalar(select(User).where(User.email == _norm(email)))
    if user is None:
        dummy_verify(password)
        raise INVALID_LOGIN
    if user.locked_until and aware(user.locked_until) > now:
        raise AppError("account_locked", "Too many failed attempts. Please try again later.", 423)
    if not user.is_active or not verify_password(user.password_hash, password):
        user.failed_login_count += 1
        if user.failed_login_count >= s.max_failed_logins:
            user.locked_until = now + timedelta(minutes=s.lockout_minutes)
            user.failed_login_count = 0
            record_audit(db, action="auth.account_locked", actor_user_id=user.id, entity_type="user", entity_id=str(user.id))
        db.commit()  # persist the counter before raising
        raise INVALID_LOGIN
    user.failed_login_count = 0
    user.locked_until = None
    record_audit(db, action="auth.login", actor_user_id=user.id, entity_type="user", entity_id=str(user.id))
    return user


def create_session(db: Session, user: User, user_agent: str | None) -> str:
    token = new_token()
    db.add(
        AuthSession(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=utcnow() + timedelta(hours=get_settings().session_ttl_hours),
            user_agent=(user_agent or "")[:255] or None,
        )
    )
    return token


def resolve_session(db: Session, token: str) -> User | None:
    s = db.scalar(
        select(AuthSession).where(AuthSession.token_hash == hash_token(token), AuthSession.revoked_at.is_(None))
    )
    if s is None or aware(s.expires_at) <= utcnow():
        return None
    user = db.get(User, s.user_id)
    return user if user and user.is_active else None


def revoke_session(db: Session, token: str) -> None:
    db.execute(
        update(AuthSession)
        .where(AuthSession.token_hash == hash_token(token), AuthSession.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )


def revoke_all_sessions(db: Session, user_id) -> None:
    db.execute(
        update(AuthSession).where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None)).values(revoked_at=utcnow())
    )


def request_password_reset(db: Session, *, email: str, sender: EmailSender) -> None:
    """Always returns silently so callers cannot learn which emails are registered."""
    user = db.scalar(select(User).where(User.email == _norm(email)))
    if user is None or not user.is_active:
        return
    token = new_token()
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=utcnow() + timedelta(minutes=get_settings().password_reset_ttl_minutes),
        )
    )
    record_audit(db, action="auth.password_reset_requested", actor_user_id=user.id, entity_type="user", entity_id=str(user.id))
    db.commit()
    sender.send_password_reset(user.email, token)


def confirm_password_reset(db: Session, *, token: str, new_password: str) -> None:
    now = utcnow()
    row = db.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_token(token), PasswordResetToken.used_at.is_(None))
    )
    if row is None or aware(row.expires_at) <= now:
        raise AppError("invalid_token", "This reset link is invalid or has expired.", 400)
    user = db.get(User, row.user_id)
    user.password_hash = hash_password(new_password)
    user.failed_login_count = 0
    user.locked_until = None
    row.used_at = now
    revoke_all_sessions(db, user.id)
    record_audit(db, action="auth.password_reset_completed", actor_user_id=user.id, entity_type="user", entity_id=str(user.id))
    db.commit()
