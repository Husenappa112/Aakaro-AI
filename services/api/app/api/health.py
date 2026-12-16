from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.db import session

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
def live():
    s = get_settings()
    return {"status": "ok", "service": s.app_name, "version": s.app_version, "env": s.app_env}


@router.get("/ready")
def ready():
    db_ok = session.check_database()
    body = {"status": "ok" if db_ok else "degraded", "checks": {"database": "ok" if db_ok else "unavailable"}}
    return JSONResponse(body, status_code=200 if db_ok else 503)
