from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.operations import BackupOut, BackupRestoreResponse
from app.security.auth import require_roles
from app.services import backup_service

router = APIRouter(prefix="/api/backups", tags=["backups"])


@router.get("")
def list_backups(
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin")),
) -> dict:
    rows = backup_service.list_backups(db)
    return {"items": [BackupOut.model_validate(row).model_dump() for row in rows]}


@router.post("", response_model=BackupOut, status_code=201)
def create_backup(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> BackupOut:
    record = backup_service.create_backup(db, actor_id=current_user.user_id)
    return BackupOut.model_validate(record)


@router.get("/{backup_id}/download")
def download_backup(
    backup_id: int,
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin")),
) -> FileResponse:
    record = backup_service.get_backup_or_404(db, backup_id)
    path = Path(record.path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Backup file not found on disk")
    return FileResponse(path, media_type="application/octet-stream", filename=record.filename)


@router.post("/{backup_id}/restore", response_model=BackupRestoreResponse)
def restore_backup(
    backup_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> BackupRestoreResponse:
    result = backup_service.restore_backup(db, backup_id, actor_id=current_user.user_id)
    return BackupRestoreResponse(**result)
