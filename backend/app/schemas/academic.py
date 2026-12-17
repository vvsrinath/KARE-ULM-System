from pydantic import BaseModel, Field


# --- Department ---
class DepartmentCreate(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=200)
    is_active: bool = True


class DepartmentUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=32)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    is_active: bool | None = None


class DepartmentOut(BaseModel):
    id: int
    code: str
    name: str
    is_active: bool

    model_config = {"from_attributes": True}


# --- Academic Year ---
class AcademicYearCreate(BaseModel):
    name: str = Field(min_length=1, max_length=32)
    start_year: int = Field(ge=2000, le=2100)
    end_year: int = Field(ge=2000, le=2100)
    is_active: bool = True


class AcademicYearUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=32)
    start_year: int | None = Field(default=None, ge=2000, le=2100)
    end_year: int | None = Field(default=None, ge=2000, le=2100)
    is_active: bool | None = None


class AcademicYearOut(BaseModel):
    id: int
    name: str
    start_year: int
    end_year: int
    is_active: bool

    model_config = {"from_attributes": True}


# --- Semester ---
class SemesterCreate(BaseModel):
    academic_year_id: int
    name: str = Field(min_length=1, max_length=100)
    semester_number: int = Field(ge=1, le=20)
    is_active: bool = True


class SemesterUpdate(BaseModel):
    academic_year_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=100)
    semester_number: int | None = Field(default=None, ge=1, le=20)
    is_active: bool | None = None


class SemesterOut(BaseModel):
    id: int
    academic_year_id: int
    name: str
    semester_number: int
    is_active: bool

    model_config = {"from_attributes": True}


class SemesterRolloverRequest(BaseModel):
    from_semester_id: int
    to_semester_id: int
    copy_assignments: bool = True
    copy_enrollments: bool = True
    copy_timetable: bool = True


# --- Class Section ---
class ClassSectionCreate(BaseModel):
    department_id: int
    semester_id: int
    name: str = Field(min_length=1, max_length=32)
    year_number: int = Field(ge=1, le=10)
    is_active: bool = True


class ClassSectionUpdate(BaseModel):
    department_id: int | None = None
    semester_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=32)
    year_number: int | None = Field(default=None, ge=1, le=10)
    is_active: bool | None = None


class ClassSectionOut(BaseModel):
    id: int
    department_id: int
    semester_id: int
    name: str
    year_number: int
    is_active: bool

    model_config = {"from_attributes": True}


# --- Subject ---
class SubjectCreate(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    department_id: int | None = None
    is_active: bool = True


class SubjectUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=64)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    department_id: int | None = None
    is_active: bool | None = None


class SubjectOut(BaseModel):
    id: int
    code: str
    name: str
    department_id: int | None
    is_active: bool

    model_config = {"from_attributes": True}


# --- Practical ---
class PracticalCreate(BaseModel):
    subject_id: int
    code: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    is_active: bool = True


class PracticalUpdate(BaseModel):
    subject_id: int | None = None
    code: str | None = Field(default=None, min_length=1, max_length=64)
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    is_active: bool | None = None


class PracticalOut(BaseModel):
    id: int
    subject_id: int
    code: str
    title: str
    description: str | None
    is_active: bool

    model_config = {"from_attributes": True}


# --- Faculty Assignment ---
class FacultyAssignmentCreate(BaseModel):
    user_id: int
    class_section_id: int
    subject_id: int | None = None
    practical_id: int | None = None
    academic_year_id: int
    is_active: bool = True


class FacultyAssignmentUpdate(BaseModel):
    user_id: int | None = None
    class_section_id: int | None = None
    subject_id: int | None = None
    practical_id: int | None = None
    academic_year_id: int | None = None
    is_active: bool | None = None


class FacultyAssignmentOut(BaseModel):
    id: int
    user_id: int
    class_section_id: int
    subject_id: int | None
    practical_id: int | None
    academic_year_id: int
    is_active: bool

    model_config = {"from_attributes": True}


# --- Timetable ---
class TimetableEntryCreate(BaseModel):
    class_section_id: int
    subject_id: int
    practical_id: int | None = None
    faculty_user_id: int | None = None
    day_of_week: int = Field(ge=0, le=6)
    start_time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    end_time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    lab_id: str | None = Field(default=None, max_length=64)
    is_active: bool = True


class TimetableEntryUpdate(BaseModel):
    class_section_id: int | None = None
    subject_id: int | None = None
    practical_id: int | None = None
    faculty_user_id: int | None = None
    day_of_week: int | None = Field(default=None, ge=0, le=6)
    start_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    end_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    lab_id: str | None = Field(default=None, max_length=64)
    is_active: bool | None = None


class TimetableEntryOut(BaseModel):
    id: int
    class_section_id: int
    subject_id: int
    practical_id: int | None
    faculty_user_id: int | None
    day_of_week: int
    start_time: str
    end_time: str
    lab_id: str | None
    is_active: bool

    model_config = {"from_attributes": True}


class ItemsResponse(BaseModel):
    items: list
