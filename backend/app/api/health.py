from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db

router = APIRouter(tags=["health"])


@router.get("/api/health")
def health_check(db: Session = Depends(get_db)) -> dict:
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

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
        "database": {"connected": db_ok, "engine": "sqlite"},
    }
