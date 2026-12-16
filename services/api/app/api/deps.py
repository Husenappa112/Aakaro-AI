from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.db.session import get_db
from app.models.user import User
from app.services import auth as auth_service

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def csrf_protect(request: Request) -> None:
    """State-changing requests must carry a custom header, which browsers will not send cross-site without CORS approval."""
    if request.method not in SAFE_METHODS and request.headers.get("x-requested-with") != "aakaro-web":
        raise AppError("csrf_failed", "Missing or invalid request header.", 403)


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(get_settings().session_cookie_name)
    user = auth_service.resolve_session(db, token) if token else None
    if user is None:
        raise AppError("not_authenticated", "Please sign in.", 401)
    return user


def require_roles(*roles: str):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if not set(roles) & set(user.role_names):
            raise AppError("forbidden", "You do not have access to this resource.", 403)
        return user

    return dependency
