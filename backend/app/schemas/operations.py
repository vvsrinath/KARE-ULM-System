from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


# --- Computers ---
def _normalize_mac_value(value):
    from app.services.computer_service import normalize_mac

    return normalize_mac(value)


def _validate_ip_value(value):
    from app.services.computer_service import validate_ip

    return validate_ip(value)


class ComputerCreate(BaseModel):
    lab_id: str = Field(default="", max_length=64)
    name: str = Field(min_length=1, max_length=100)
    hostname: str | None = Field(default=None, max_length=255)
    ip_address: str | None = Field(default=None, max_length=64)
    mac_address: str | None = Field(default=None, max_length=32)
    specs: str | None = None
    status: str = Field(default="available", max_length=30, pattern=r"^(available|offline|maintenance)$")

    _mac = field_validator("mac_address", mode="before")(_normalize_mac_value)
    _ip = field_validator("ip_address", mode="before")(_validate_ip_value)


class ComputerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    hostname: str | None = Field(default=None, max_length=255)
    ip_address: str | None = Field(default=None, max_length=64)
    mac_address: str | None = Field(default=None, max_length=32)
    specs: str | None = None
    status: str | None = Field(default=None, max_length=30, pattern=r"^(available|offline|maintenance)$")
    is_active: bool | None = None

    _mac = field_validator("mac_address", mode="before")(_normalize_mac_value)
    _ip = field_validator("ip_address", mode="before")(_validate_ip_value)


class ComputerOut(BaseModel):
    id: int
    lab_id: str
    name: str
    hostname: str | None
    ip_address: str | None
    mac_address: str | None = None
    status: str
    specs: str | None
    is_active: bool

    model_config = {"from_attributes": True}


# --- Practical sessions ---
class PracticalSessionCreate(BaseModel):
    lab_id: str = Field(default="", max_length=64)
    title: str = Field(min_length=1, max_length=255)
    practical_id: int | None = None
    faculty_id: int | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    notes: str | None = None


class SessionGenerateRequest(BaseModel):
    date_from: date
    date_to: date
    lab_id: str | None = None


class PracticalSessionOut(BaseModel):
    id: int
    lab_id: str
    practical_id: int | None
    faculty_id: int | None
    title: str
    status: str
    exam_mode: bool
    starts_at: datetime | None
    ends_at: datetime | None
    notes: str | None

    model_config = {"from_attributes": True}


class SessionStudentCreate(BaseModel):
    student_id: int


class SessionStudentOut(BaseModel):
    id: int
    session_id: int
    student_id: int
    status: str

    model_config = {"from_attributes": True}


# --- Allocation ---
class AllocateRequest(BaseModel):
    mode: Literal["auto", "manual"] = "auto"
    student_id: int | None = None
    computer_id: int | None = None


class AllocationOut(BaseModel):
    id: int
    session_id: int
    student_id: int
    computer_id: int
    status: str
    allocated_at: datetime
    released_at: datetime | None

    model_config = {"from_attributes": True}


# --- Attendance ---
class AttendanceCreate(BaseModel):
    session_id: int
    student_id: int
    status: str = Field(default="present", max_length=30)
    source: str = Field(default="manual", max_length=50)
    computer_id: int | None = None
    device_id: str | None = None
    notes: str | None = None


class AttendanceOut(BaseModel):
    id: int
    session_id: int
    student_id: int
    computer_id: int | None
    device_id: str | None
    status: str
    source: str
    marked_at: datetime
    notes: str | None

    model_config = {"from_attributes": True}


# --- Client operations (PySide6) ---
class ClientSessionInfo(BaseModel):
    id: int
    title: str
    status: str
    starts_at: datetime | None
    ends_at: datetime | None
    exam_mode: bool


class ClientAllocationInfo(BaseModel):
    id: int
    computer_id: int
    computer_name: str
    status: str


class ClientAttendanceInfo(BaseModel):
    id: int
    status: str
    marked_at: datetime


class ClientMeSessionResponse(BaseModel):
    device_id: str
    session: ClientSessionInfo | None
    allocation: ClientAllocationInfo | None
    attendance: ClientAttendanceInfo | None


class ClientAttendanceRequest(BaseModel):
    device_id: str = Field(min_length=8, max_length=128)
    session_id: int
    status: str = Field(default="present", max_length=30)


class ClientAttendanceResponse(BaseModel):
    id: int
    status: str
    message: str


class ClientExamInfo(BaseModel):
    id: int
    title: str
    course_code: str | None = None
    status: str
    starts_at: datetime | None = None
    ends_at: datetime | None = None


class ClientExamAllocationInfo(BaseModel):
    id: int
    computer_id: int
    computer_name: str
    seat_label: str | None = None
    status: str


class ClientExamResponse(BaseModel):
    device_id: str
    exam: ClientExamInfo | None
    allocation: ClientExamAllocationInfo | None
    attendance: ClientAttendanceInfo | None


class ClientExamAttendanceRequest(BaseModel):
    device_id: str = Field(min_length=8, max_length=128)
    exam_session_id: int
    status: str = Field(default="present", max_length=30)


# --- Exam ---
class ExamSessionCreate(BaseModel):
    lab_id: str = Field(default="", max_length=64)
    title: str = Field(min_length=1, max_length=255)
    course_code: str | None = Field(default=None, max_length=100)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    notes: str | None = None


class ExamSessionOut(BaseModel):
    id: int
    lab_id: str
    title: str
    course_code: str | None
    status: str
    starts_at: datetime | None
    ends_at: datetime | None
    notes: str | None

    model_config = {"from_attributes": True}


class ExamRosterCreate(BaseModel):
    student_id: int
    seat_label: str | None = Field(default=None, max_length=50)


class ExamRosterOut(BaseModel):
    id: int
    exam_session_id: int
    student_id: int
    seat_label: str | None

    model_config = {"from_attributes": True}


class ExamAllocateRequest(BaseModel):
    mode: Literal["auto", "manual"] = "auto"
    student_id: int | None = None
    computer_id: int | None = None


class ExamAllocationOut(BaseModel):
    id: int
    exam_session_id: int
    student_id: int
    computer_id: int
    status: str
    allocated_at: datetime
    released_at: datetime | None

    model_config = {"from_attributes": True}


class ExamAttendanceCreate(BaseModel):
    student_id: int
    status: str = Field(default="present", max_length=30)
    source: str = Field(default="manual", max_length=50)
    computer_id: int | None = None
    device_id: str | None = None
    notes: str | None = None


class ExamAttendanceOut(BaseModel):
    id: int
    exam_session_id: int
    student_id: int
    computer_id: int | None
    device_id: str | None
    status: str
    source: str
    marked_at: datetime
    notes: str | None

    model_config = {"from_attributes": True}


# --- Maintenance ---
class MaintenanceCreate(BaseModel):
    computer_id: int
    issue: str = Field(min_length=1)
    reported_by: str | None = Field(default=None, max_length=128)


class MaintenanceResolve(BaseModel):
    resolution_notes: str | None = None


class MaintenanceOut(BaseModel):
    id: int
    computer_id: int
    reported_by: str | None
    issue: str
    status: str
    reported_at: datetime
    resolved_at: datetime | None
    resolution_notes: str | None

    model_config = {"from_attributes": True}


# --- Monitoring / backups / generic ---
class MonitoringOverview(BaseModel):
    lab_id: str | None = None
    total_devices: int
    online_devices: int
    active_sessions: int
    active_allocations: int
    active_exam_sessions: int
    computers_total: int
    computers_in_maintenance: int
    generated_at: datetime
    # Compatibility counters for the dashboard UI.
    total_computers: int = 0
    online: int = 0
    offline: int = 0
    pending_devices: int = 0


class BackupOut(BaseModel):
    id: int
    filename: str
    path: str
    size_bytes: int
    created_by: str | None
    status: str
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class BackupRestoreResponse(BaseModel):
    id: int
    status: str
    message: str
    restore_path: str


class OkResponse(BaseModel):
    ok: bool = True
    message: str
