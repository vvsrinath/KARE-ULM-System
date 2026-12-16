from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.foundation import InstallationOut
from app.security.auth import require_roles
from app.services import settings_service

router = APIRouter(prefix="/api/v1", tags=["v1-installation"])


@router.get("/installation", response_model=InstallationOut)
def installation(
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> InstallationOut:
    record = settings_service.get_installation(db)
    return InstallationOut(
        installation_id=record.installation_id,
        lab_id=record.lab_id,
        product_version=record.product_version,
        schema_version=record.schema_version,
        installed_at=record.installed_at.isoformat(),
        updated_at=record.updated_at.isoformat(),
        settings=settings_service.list_settings(db),
    )
