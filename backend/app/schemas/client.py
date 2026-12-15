from datetime import datetime

from pydantic import BaseModel, Field


class ClientConfigResponse(BaseModel):
    short_name: str
    institution: str
    former_institution: str
    system_name: str
    software_name: str
    lab_id: str
    lab_name: str
    service: str
    api_version: str
    enrollment_code_required: bool
    features: dict[str, bool]


class DeviceEnrollRequest(BaseModel):
    device_id: str = Field(min_length=8, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    device_name: str = Field(min_length=1, max_length=200)
    os_info: str | None = Field(default=None, max_length=255)
    app_version: str | None = Field(default=None, max_length=50)
    enrollment_code: str | None = Field(default=None, max_length=128)


class DeviceEnrollResponse(BaseModel):
    device_id: str
    lab_id: str
    status: str
    message: str


class DeviceStatusResponse(BaseModel):
    device_id: str
    status: str
    enrolled_at: datetime
    last_seen_at: datetime | None


class HeartbeatResponse(BaseModel):
    device_id: str
    status: str
    server_time: datetime
