from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.operations import Computer, ComputerMaintenance
from app.models.system import AuditLog


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _audit(db: Session, *, actor_id: str | None, action: str, entity_type: str, entity_id: str | None, details: str | None = None) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details=details))


def list_maintenance(db: Session, *, status: str | None = None, computer_id: int | None = None) -> list[ComputerMaintenance]:
    q = db.query(ComputerMaintenance)
    if status:
        q = q.filter(ComputerMaintenance.status == status)
    if computer_id is not None:
        q = q.filter(ComputerMaintenance.computer_id == computer_id)
    return q.order_by(ComputerMaintenance.id.desc()).all()


def create_maintenance(db: Session, payload, *, actor_id: str | None = None) -> ComputerMaintenance:
    computer = db.query(Computer).filter(Computer.id == payload.computer_id).first()
    if computer is None:
        raise HTTPException(status_code=404, detail="Computer not found")
    record = ComputerMaintenance(
        computer_id=payload.computer_id,
        reported_by=payload.reported_by,
        issue=payload.issue.strip(),
        status="open",
        reported_at=_now(),
    )
    db.add(record)
    computer.status = "maintenance"
    db.add(computer)
    _audit(db, actor_id=actor_id, action="maintenance_opened", entity_type="computer_maintenance", entity_id=None, details=f"computer_id={computer.id}")
    db.commit()
    db.refresh(record)
    return record


def resolve_maintenance(db: Session, maintenance_id: int, *, resolution_notes: str | None = None, actor_id: str | None = None) -> ComputerMaintenance:
    record = db.query(ComputerMaintenance).filter(ComputerMaintenance.id == maintenance_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Maintenance record not found")
    if record.status == "resolved":
        return record
    record.status = "resolved"
    record.resolved_at = _now()
    record.resolution_notes = resolution_notes
    db.add(record)

    computer = db.query(Computer).filter(Computer.id == record.computer_id).first()
    if computer is not None:
        other_open = (
            db.query(ComputerMaintenance)
            .filter(
                ComputerMaintenance.computer_id == computer.id,
                ComputerMaintenance.status == "open",
                ComputerMaintenance.id != record.id,
            )
            .first()
        )
        if other_open is None:
            computer.status = "available"
            db.add(computer)
    _audit(db, actor_id=actor_id, action="maintenance_resolved", entity_type="computer_maintenance", entity_id=str(record.id), details=f"computer_id={record.computer_id}")
    db.commit()
    db.refresh(record)
    return record
