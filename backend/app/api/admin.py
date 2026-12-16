from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.system import AuditLog
from app.schemas.student import DeviceActionResponse, DevicesListResponse
from app.security.auth import require_roles
from app.services import device_admin_service

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/devices", response_model=DevicesListResponse)
def list_devices(
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> DevicesListResponse:
    return DevicesListResponse(items=device_admin_service.list_devices(db))


@router.post("/devices/{device_id}/approve", response_model=DeviceActionResponse)
def approve_device(
    device_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "faculty")),
) -> DeviceActionResponse:
    return device_admin_service.approve_device(db, device_id, actor_id=current_user.user_id)


@router.post("/devices/{device_id}/revoke", response_model=DeviceActionResponse)
def revoke_device(
    device_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "faculty")),
) -> DeviceActionResponse:
    return device_admin_service.revoke_device(db, device_id, actor_id=current_user.user_id)


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = Query(default=200, ge=1, le=1000),
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin")),
) -> dict[str, list[dict[str, Any]]]:
    rows = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(limit).all()
    return {
        "items": [
            {
                "id": row.id,
                "actor_id": row.actor_id,
                "action": row.action,
                "entity_type": row.entity_type,
                "entity_id": row.entity_id,
                "details": row.details,
                "created_at": row.created_at,
            }
            for row in rows
        ]
    }
