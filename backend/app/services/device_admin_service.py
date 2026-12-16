"""Admin device management services."""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.device import StudentDevice
from app.models.system import AuditLog
from app.schemas.student import DeviceActionResponse, DeviceOut


def _audit(db: Session, *, actor_id: str | None, action: str, device_id: str, details: str | None = None) -> None:
    db.add(
        AuditLog(
            actor_id=actor_id,
            action=action,
            entity_type="student_device",
            entity_id=device_id,
            details=details,
        )
    )


def list_devices(db: Session) -> list[DeviceOut]:
    devices = (
        db.query(StudentDevice)
        .filter(StudentDevice.lab_id == settings.lab_id)
        .order_by(StudentDevice.id.asc())
        .all()
    )
    return [DeviceOut.model_validate(d) for d in devices]


def _get_device_or_404(db: Session, device_id: str) -> StudentDevice:
    device = (
        db.query(StudentDevice)
        .filter(StudentDevice.device_id == device_id, StudentDevice.lab_id == settings.lab_id)
        .first()
    )
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


def approve_device(db: Session, device_id: str, *, actor_id: str | None = None) -> DeviceActionResponse:
    device = _get_device_or_404(db, device_id)
    old_status = device.status
    device.status = "approved"
    db.add(device)
    _audit(db, actor_id=actor_id, action="device_approved", device_id=device_id, details=f"from={old_status};to=approved")
    db.commit()
    return DeviceActionResponse(device_id=device_id, status=device.status, message="Device approved")


def revoke_device(db: Session, device_id: str, *, actor_id: str | None = None) -> DeviceActionResponse:
    device = _get_device_or_404(db, device_id)
    old_status = device.status
    device.status = "revoked"
    db.add(device)
    _audit(db, actor_id=actor_id, action="device_revoked", device_id=device_id, details=f"from={old_status};to=revoked")
    db.commit()
    return DeviceActionResponse(device_id=device_id, status=device.status, message="Device revoked")
