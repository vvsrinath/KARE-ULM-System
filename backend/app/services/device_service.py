import secrets
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.system import AuditLog
from app.repositories.device_repository import DeviceRepository
from app.schemas.client import (
    ClientConfigResponse,
    DeviceEnrollRequest,
    DeviceEnrollResponse,
    DeviceStatusResponse,
    HeartbeatResponse,
)


def get_client_config() -> ClientConfigResponse:
    return ClientConfigResponse(
        short_name=settings.short_name,
        institution=settings.institution_name,
        former_institution=settings.former_institution_name,
        system_name=settings.system_name,
        software_name=settings.app_name,
        lab_id=settings.lab_id,
        lab_name=settings.lab_name,
        service=settings.service_name,
        api_version="0.1.0",
        enrollment_code_required=settings.enrollment_code_required,
        features={
            "health": True,
            "device_enrollment": True,
            "sessions": True,
            "pc_allocation": True,
            "attendance": True,
            "examination_mode": False,
            "semester_lifecycle": True,
        },
    )


def _check_enrollment_code(payload: DeviceEnrollRequest) -> None:
    if not settings.enrollment_code_required:
        return
    supplied = (payload.enrollment_code or "").strip()
    if not supplied or not secrets.compare_digest(supplied, settings.student_enrollment_code):
        raise HTTPException(status_code=401, detail="Invalid enrollment code")


def enroll_device(db: Session, payload: DeviceEnrollRequest) -> DeviceEnrollResponse:
    _check_enrollment_code(payload)

    repo = DeviceRepository(db)
    existing = repo.get(payload.device_id, settings.lab_id)
    if existing is not None and existing.status == "revoked":
        raise HTTPException(status_code=403, detail="This device was revoked. Contact the lab faculty.")

    try:
        device = repo.upsert(
            device_id=payload.device_id,
            lab_id=settings.lab_id,
            device_name=payload.device_name.strip(),
            os_info=payload.os_info,
            app_version=payload.app_version,
        )
        db.add(
            AuditLog(
                actor_id=payload.device_id,
                action="device_enrolled",
                entity_type="student_device",
                entity_id=payload.device_id,
                details=f"device_name={payload.device_name.strip()}; os={payload.os_info or '-'}",
            )
        )
        db.commit()
    except HTTPException:
        raise
    except Exception as exc:  # pragma: no cover - defensive rollback
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Could not enroll device: {exc}")

    db.refresh(device)
    return DeviceEnrollResponse(
        device_id=device.device_id,
        lab_id=device.lab_id,
        status=device.status,
        message="This PC is enrolled with the local lab server.",
    )


def get_device_status(db: Session, device_id: str) -> DeviceStatusResponse:
    device = DeviceRepository(db).get(device_id, settings.lab_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device is not enrolled on this lab server")
    return DeviceStatusResponse(
        device_id=device.device_id,
        status=device.status,
        enrolled_at=device.enrolled_at,
        last_seen_at=device.last_seen_at,
    )


def record_heartbeat(db: Session, device_id: str) -> HeartbeatResponse:
    device = DeviceRepository(db).get(device_id, settings.lab_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device is not enrolled on this lab server")
    if device.status == "revoked":
        raise HTTPException(status_code=403, detail="This device was revoked. Contact the lab faculty.")

    try:
        DeviceRepository(db).touch(device)
        db.commit()
    except Exception as exc:  # pragma: no cover - defensive rollback
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Could not record heartbeat: {exc}")

    return HeartbeatResponse(
        device_id=device.device_id,
        status=device.status,
        server_time=datetime.now(timezone.utc),
    )
