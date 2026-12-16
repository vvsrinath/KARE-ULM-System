from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.services import settings_service

router = APIRouter(prefix="/api/v1", tags=["v1-health"])


@router.get("/health")
def health_v1(db: Session = Depends(get_db)) -> dict:
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    installation_id = None
    if db_ok:
        try:
            installation_id = settings_service.get_installation(db).installation_id
        except Exception:
            installation_id = None
    return {
        "status": "ok" if db_ok else "degraded",
        "api_version": "v1",
        "product_version": settings.product_version,
        "service": settings.service_name,
        "software_name": settings.app_name,
        "short_name": settings.short_name,
        "institution": settings.institution_name,
        "former_institution": settings.former_institution_name,
        "system_name": settings.system_name,
        "environment": settings.app_env,
        "lab_id": settings.lab_id,
        "installation_id": installation_id,
        "database": {"connected": db_ok, "engine": "sqlite"},
    }
