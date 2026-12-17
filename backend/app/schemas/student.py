from datetime import datetime
from pydantic import BaseModel, Field


class StudentOut(BaseModel):
    id: int
    register_no: str
    full_name: str
    email: str | None
    department_id: int
    is_active: bool

    model_config = {"from_attributes": True}


class StudentEnrollmentOut(BaseModel):
    id: int
    student_id: int
    academic_year_id: int
    semester_id: int
    class_section_id: int
    enrolled_at: datetime
    status: str

    model_config = {"from_attributes": True}


class StudentDetailOut(StudentOut):
    enrollments: list[StudentEnrollmentOut] = []


class StudentUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    email: str | None = None
    department_id: int | None = None
    is_active: bool | None = None


class StudentsListResponse(BaseModel):
    items: list[StudentOut]


class StudentImportError(BaseModel):
    row: int
    register_no: str | None = None
    error: str


class StudentImportResponse(BaseModel):
    created: int
    updated: int
    skipped: int
    errors: list[StudentImportError]


class DeviceOut(BaseModel):
    id: int
    device_id: str
    device_name: str
    os_info: str | None
    app_version: str | None
    lab_id: str
    status: str
    enrolled_at: datetime
    last_seen_at: datetime | None

    model_config = {"from_attributes": True}


class DevicesListResponse(BaseModel):
    items: list[DeviceOut]


class DeviceActionResponse(BaseModel):
    device_id: str
    status: str
    message: str
