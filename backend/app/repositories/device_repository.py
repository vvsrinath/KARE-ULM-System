from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.device import StudentDevice


class DeviceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, device_id: str, lab_id: str) -> StudentDevice | None:
        return (
            self.db.query(StudentDevice)
            .filter(StudentDevice.device_id == device_id, StudentDevice.lab_id == lab_id)
            .first()
        )

    def upsert(
        self,
        *,
        device_id: str,
        lab_id: str,
        device_name: str,
        os_info: str | None,
        app_version: str | None,
    ) -> StudentDevice:
        device = self.get(device_id, lab_id)
        if device is None:
            device = StudentDevice(
                device_id=device_id,
                lab_id=lab_id,
                device_name=device_name,
                os_info=os_info,
                app_version=app_version,
                status="approved",
            )
            self.db.add(device)
        else:
            device.device_name = device_name
            device.os_info = os_info
            device.app_version = app_version
            if device.status != "revoked":
                device.status = "approved"
            self.db.add(device)
        self.db.flush()
        return device

    def touch(self, device: StudentDevice) -> StudentDevice:
        device.last_seen_at = datetime.now(timezone.utc)
        self.db.add(device)
        self.db.flush()
        return device
