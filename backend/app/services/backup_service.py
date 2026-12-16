import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.system import AuditLog
from app.models.operations import BackupRecord as BackupRecordModel


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _audit(db: Session, *, actor_id: str | None, action: str, entity_type: str, entity_id: str | None, details: str | None = None) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details=details))


def _resolve_sqlite_path(database_url: str) -> Path:
    if not database_url.startswith("sqlite"):
        raise HTTPException(status_code=400, detail="Backups are only supported for SQLite databases")
    # sqlite:///./file.db or sqlite:////abs/path.db
    path = database_url.removeprefix("sqlite:///")
    if database_url.startswith("sqlite:////"):
        path = "/" + database_url.removeprefix("sqlite:////")
    p = Path(path)
    if not p.is_absolute():
        # resolve relative to backend working dir
        p = (Path.cwd() / p).resolve()
    return p


def _safe_filename(prefix: str = "kare_ulm_backup") -> str:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{prefix}_{ts}.db"


def create_backup(db: Session, *, actor_id: str | None = None) -> BackupRecordModel:
    src = _resolve_sqlite_path(settings.database_url)
    if not src.exists():
        raise HTTPException(status_code=404, detail=f"Database file not found: {src}")

    backup_dir = settings.backup_path
    backup_dir.mkdir(parents=True, exist_ok=True)
    filename = _safe_filename()
    dest = backup_dir / filename

    # Use sqlite3 backup API for a consistent snapshot.
    src_conn = sqlite3.connect(str(src))
    dest_conn = sqlite3.connect(str(dest))
    try:
        src_conn.backup(dest_conn)
        dest_conn.commit()
    finally:
        dest_conn.close()
        src_conn.close()

    size = dest.stat().st_size
    record = BackupRecordModel(
        filename=filename,
        path=str(dest),
        size_bytes=size,
        created_by=actor_id,
        status="created",
        notes="SQLite online backup created",
    )
    db.add(record)
    _audit(db, actor_id=actor_id, action="backup_created", entity_type="backup_record", entity_id=None, details=f"filename={filename};size={size}")
    db.commit()
    db.refresh(record)
    return record


def list_backups(db: Session) -> list[BackupRecordModel]:
    return db.query(BackupRecordModel).order_by(BackupRecordModel.id.desc()).all()


def get_backup_or_404(db: Session, backup_id: int) -> BackupRecordModel:
    record = db.query(BackupRecordModel).filter(BackupRecordModel.id == backup_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Backup record not found")
    return record


def validate_sqlite_file(path: Path) -> None:
    if not path.exists():
        raise HTTPException(status_code=404, detail="Backup file not found on disk")
    conn = sqlite3.connect(str(path))
    try:
        row = conn.execute("PRAGMA integrity_check;").fetchone()
        result = (row[0] if row else "").lower()
        if result != "ok":
            raise HTTPException(status_code=400, detail=f"Backup integrity check failed: {result}")
    finally:
        conn.close()


def restore_backup(db: Session, backup_id: int, *, actor_id: str | None = None) -> dict:
    record = get_backup_or_404(db, backup_id)
    backup_path = Path(record.path)
    validate_sqlite_file(backup_path)

    # Do NOT overwrite the live DB while running. Stage a restore file and require restart.
    live = _resolve_sqlite_path(settings.database_url)
    pending = live.with_name(live.name + ".restore-pending")
    # Copy bytes to pending file.
    pending.write_bytes(backup_path.read_bytes())
    # Validate the staged file too.
    validate_sqlite_file(pending)

    record.status = "restore_pending"
    record.notes = f"Restore staged to {pending}. Restart required to apply."
    db.add(record)
    _audit(db, actor_id=actor_id, action="backup_restore_staged", entity_type="backup_record", entity_id=str(record.id), details=f"pending={pending}")
    db.commit()
    db.refresh(record)
    return {
        "id": record.id,
        "status": record.status,
        "message": "Backup validated and staged as .restore-pending. Do not overwrite a live DB; stop the server and replace the DB file with the pending file during a maintenance window, then restart.",
        "restore_path": str(pending),
    }
