from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.security.auth import require_roles, utcnow
from app.services import licence_service

router = APIRouter(prefix="/api/v1/licence", tags=["v1-licence"])


@router.get("")
def licence_status(
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> dict:
    effective = licence_service.effective_licence(db, now=utcnow())
    return {
        **effective,
        "public_key_configured": bool((settings.licence_public_key or "").strip()),
        "grace_days": int(settings.licence_grace_days or 0),
    }


@router.post("/import")
async def import_licence(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> dict:
    content = file.file.read()
    return licence_service.import_licence(db, content, actor_id=current_user.user_id)
