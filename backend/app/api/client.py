from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.client import (
    ClientConfigResponse,
    DeviceEnrollRequest,
    DeviceEnrollResponse,
    DeviceStatusResponse,
    HeartbeatResponse,
)
from app.services import device_service

router = APIRouter(prefix="/api/client", tags=["student-client"])


@router.get("/config", response_model=ClientConfigResponse)
def get_client_config() -> ClientConfigResponse:
    return device_service.get_client_config()


@router.post("/devices/enroll", response_model=DeviceEnrollResponse)
def enroll_device(payload: DeviceEnrollRequest, db: Session = Depends(get_db)) -> DeviceEnrollResponse:
    return device_service.enroll_device(db, payload)


@router.get("/devices/{device_id}", response_model=DeviceStatusResponse)
def get_device_status(device_id: str, db: Session = Depends(get_db)) -> DeviceStatusResponse:
    return device_service.get_device_status(db, device_id)


@router.post("/devices/{device_id}/heartbeat", response_model=HeartbeatResponse)
async def record_heartbeat(device_id: str, db: Session = Depends(get_db)) -> HeartbeatResponse:
    result = device_service.record_heartbeat(db, device_id)
    from app.monitoring.manager import notify_device_update

    try:
        await notify_device_update(
            device_id=result.device_id,
            status=result.status,
            last_seen_at=result.server_time.isoformat(),
        )
    except Exception:
        # Live notifications are best-effort; heartbeat recording already succeeded.
        pass
    return result
