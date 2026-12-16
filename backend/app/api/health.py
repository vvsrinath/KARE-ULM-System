from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.services import semester_service

router = APIRouter(tags=["health"])


@router.get("/api/health")
def health_check(db: Session = Depends(get_db)) -> dict:
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    semester = None
    if db_ok:
        try:
            semester = semester_service.get_status(db)
        except Exception:
            semester = None

    return {
        "status": "ok" if db_ok else "degraded",
        "service": settings.service_name,
        "software_name": settings.app_name,
        "short_name": settings.short_name,
        "institution": settings.institution_name,
        "former_institution": settings.former_institution_name,
        "system_name": settings.system_name,
        "environment": settings.app_env,
        "lab_id": settings.lab_id,
        "semester_locked": bool(semester and semester["locked"]),
        "semester_expires_at": semester["expires_at"] if semester else None,
        "semester_days_remaining": semester["days_remaining"] if semester else None,
        "database": {"connected": db_ok, "engine": "sqlite"},
    }
