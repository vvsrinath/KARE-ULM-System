"""Academic master data services (CRUD + validation + audit)."""

from __future__ import annotations

import csv
import io

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.academic import (
    AcademicYear,
    ClassSection,
    Department,
    FacultyAssignment,
    Practical,
    Semester,
    StudentEnrollment,
    Subject,
    TimetableEntry,
)
from app.core.config import settings
from app.models.system import AuditLog
from app.models.user import User


def _audit(db: Session, *, actor_id: str | None, action: str, entity_type: str, entity_id: str | None, details: str | None = None) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details=details))


def _get_or_404(db: Session, model, obj_id: int, label: str):
    obj = db.get(model, obj_id)
    if obj is None:
        raise HTTPException(status_code=404, detail=f"{label} not found")
    return obj


def _require_fk(db: Session, model, obj_id: int | None, label: str) -> None:
    if obj_id is None:
        return
    if db.get(model, obj_id) is None:
        raise HTTPException(status_code=400, detail=f"Invalid {label}: {obj_id}")


def _commit_or_conflict(db: Session, message: str = "Constraint violation"):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=message) from exc


# -------------------- Departments --------------------

def list_departments(db: Session) -> list[Department]:
    return db.query(Department).order_by(Department.id.asc()).all()


def create_department(db: Session, payload, *, actor_id: str | None = None) -> Department:
    obj = Department(code=payload.code.strip().upper(), name=payload.name.strip(), is_active=payload.is_active)
    db.add(obj)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Department code already exists") from exc
    _audit(db, actor_id=actor_id, action="department_created", entity_type="department", entity_id=str(obj.id), details=obj.code)
    db.commit()
    db.refresh(obj)
    return obj


def update_department(db: Session, obj_id: int, payload, *, actor_id: str | None = None) -> Department:
    obj = _get_or_404(db, Department, obj_id, "Department")
    data = payload.model_dump(exclude_unset=True)
    if "code" in data and data["code"] is not None:
        data["code"] = data["code"].strip().upper()
    if "name" in data and data["name"] is not None:
        data["name"] = data["name"].strip()
    for k, v in data.items():
        setattr(obj, k, v)
    db.add(obj)
    _audit(db, actor_id=actor_id, action="department_updated", entity_type="department", entity_id=str(obj.id), details=",".join(data.keys()))
    _commit_or_conflict(db, "Department code already exists")
    db.refresh(obj)
    return obj


def delete_department(db: Session, obj_id: int, *, actor_id: str | None = None) -> dict:
    obj = _get_or_404(db, Department, obj_id, "Department")
    obj.is_active = False
    db.add(obj)
    _audit(db, actor_id=actor_id, action="department_deactivated", entity_type="department", entity_id=str(obj.id))
    db.commit()
    return {"status": "deactivated", "id": obj_id}


# -------------------- Academic Years --------------------

def list_academic_years(db: Session) -> list[AcademicYear]:
    return db.query(AcademicYear).order_by(AcademicYear.id.asc()).all()


def create_academic_year(db: Session, payload, *, actor_id: str | None = None) -> AcademicYear:
    if payload.end_year < payload.start_year:
        raise HTTPException(status_code=400, detail="end_year must be >= start_year")
    obj = AcademicYear(name=payload.name.strip(), start_year=payload.start_year, end_year=payload.end_year, is_active=payload.is_active)
    db.add(obj)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Academic year already exists") from exc
    _audit(db, actor_id=actor_id, action="academic_year_created", entity_type="academic_year", entity_id=str(obj.id), details=obj.name)
    db.commit()
    db.refresh(obj)
    return obj


def update_academic_year(db: Session, obj_id: int, payload, *, actor_id: str | None = None) -> AcademicYear:
    obj = _get_or_404(db, AcademicYear, obj_id, "Academic year")
    data = payload.model_dump(exclude_unset=True)
    if "name" in data and data["name"] is not None:
        data["name"] = data["name"].strip()
    for k, v in data.items():
        setattr(obj, k, v)
    if obj.end_year < obj.start_year:
        raise HTTPException(status_code=400, detail="end_year must be >= start_year")
    db.add(obj)
    _audit(db, actor_id=actor_id, action="academic_year_updated", entity_type="academic_year", entity_id=str(obj.id), details=",".join(data.keys()))
    _commit_or_conflict(db, "Academic year already exists")
    db.refresh(obj)
    return obj


def delete_academic_year(db: Session, obj_id: int, *, actor_id: str | None = None) -> dict:
    obj = _get_or_404(db, AcademicYear, obj_id, "Academic year")
    obj.is_active = False
    db.add(obj)
    _audit(db, actor_id=actor_id, action="academic_year_deactivated", entity_type="academic_year", entity_id=str(obj.id))
    db.commit()
    return {"status": "deactivated", "id": obj_id}


# -------------------- Semesters --------------------

def list_semesters(db: Session) -> list[Semester]:
    return db.query(Semester).order_by(Semester.id.asc()).all()


def create_semester(db: Session, payload, *, actor_id: str | None = None) -> Semester:
    _require_fk(db, AcademicYear, payload.academic_year_id, "academic_year_id")
    obj = Semester(
        academic_year_id=payload.academic_year_id,
        name=payload.name.strip(),
        semester_number=payload.semester_number,
        is_active=payload.is_active,
    )
    db.add(obj)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Semester already exists for this academic year") from exc
    _audit(db, actor_id=actor_id, action="semester_created", entity_type="semester", entity_id=str(obj.id))
    db.commit()
    db.refresh(obj)
    return obj


def update_semester(db: Session, obj_id: int, payload, *, actor_id: str | None = None) -> Semester:
    obj = _get_or_404(db, Semester, obj_id, "Semester")
    data = payload.model_dump(exclude_unset=True)
    if "academic_year_id" in data and data["academic_year_id"] is not None:
        _require_fk(db, AcademicYear, data["academic_year_id"], "academic_year_id")
    if "name" in data and data["name"] is not None:
        data["name"] = data["name"].strip()
    for k, v in data.items():
        setattr(obj, k, v)
    db.add(obj)
    _audit(db, actor_id=actor_id, action="semester_updated", entity_type="semester", entity_id=str(obj.id), details=",".join(data.keys()))
    _commit_or_conflict(db, "Semester already exists for this academic year")
    db.refresh(obj)
    return obj


def delete_semester(db: Session, obj_id: int, *, actor_id: str | None = None) -> dict:
    obj = _get_or_404(db, Semester, obj_id, "Semester")
    obj.is_active = False
    db.add(obj)
    _audit(db, actor_id=actor_id, action="semester_deactivated", entity_type="semester", entity_id=str(obj.id))
    db.commit()
    return {"status": "deactivated", "id": obj_id}


# -------------------- Class Sections --------------------

def list_class_sections(db: Session) -> list[ClassSection]:
    return db.query(ClassSection).order_by(ClassSection.id.asc()).all()


def create_class_section(db: Session, payload, *, actor_id: str | None = None) -> ClassSection:
    _require_fk(db, Department, payload.department_id, "department_id")
    _require_fk(db, Semester, payload.semester_id, "semester_id")
    obj = ClassSection(
        department_id=payload.department_id,
        semester_id=payload.semester_id,
        name=payload.name.strip(),
        year_number=payload.year_number,
        is_active=payload.is_active,
    )
    db.add(obj)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Class section already exists") from exc
    _audit(db, actor_id=actor_id, action="class_section_created", entity_type="class_section", entity_id=str(obj.id))
    db.commit()
    db.refresh(obj)
    return obj


def update_class_section(db: Session, obj_id: int, payload, *, actor_id: str | None = None) -> ClassSection:
    obj = _get_or_404(db, ClassSection, obj_id, "Class section")
    data = payload.model_dump(exclude_unset=True)
    if "department_id" in data and data["department_id"] is not None:
        _require_fk(db, Department, data["department_id"], "department_id")
    if "semester_id" in data and data["semester_id"] is not None:
        _require_fk(db, Semester, data["semester_id"], "semester_id")
    if "name" in data and data["name"] is not None:
        data["name"] = data["name"].strip()
    for k, v in data.items():
        setattr(obj, k, v)
    db.add(obj)
    _audit(db, actor_id=actor_id, action="class_section_updated", entity_type="class_section", entity_id=str(obj.id), details=",".join(data.keys()))
    _commit_or_conflict(db, "Class section already exists")
    db.refresh(obj)
    return obj


def delete_class_section(db: Session, obj_id: int, *, actor_id: str | None = None) -> dict:
    obj = _get_or_404(db, ClassSection, obj_id, "Class section")
    obj.is_active = False
    db.add(obj)
    _audit(db, actor_id=actor_id, action="class_section_deactivated", entity_type="class_section", entity_id=str(obj.id))
    db.commit()
    return {"status": "deactivated", "id": obj_id}


# -------------------- Subjects --------------------

def list_subjects(db: Session) -> list[Subject]:
    return db.query(Subject).order_by(Subject.id.asc()).all()


def create_subject(db: Session, payload, *, actor_id: str | None = None) -> Subject:
    _require_fk(db, Department, payload.department_id, "department_id")
    obj = Subject(
        code=payload.code.strip().upper(),
        name=payload.name.strip(),
        department_id=payload.department_id,
        is_active=payload.is_active,
    )
    db.add(obj)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Subject code already exists") from exc
    _audit(db, actor_id=actor_id, action="subject_created", entity_type="subject", entity_id=str(obj.id), details=obj.code)
    db.commit()
    db.refresh(obj)
    return obj


def update_subject(db: Session, obj_id: int, payload, *, actor_id: str | None = None) -> Subject:
    obj = _get_or_404(db, Subject, obj_id, "Subject")
    data = payload.model_dump(exclude_unset=True)
    if "department_id" in data:
        _require_fk(db, Department, data["department_id"], "department_id")
    if "code" in data and data["code"] is not None:
        data["code"] = data["code"].strip().upper()
    if "name" in data and data["name"] is not None:
        data["name"] = data["name"].strip()
    for k, v in data.items():
        setattr(obj, k, v)
    db.add(obj)
    _audit(db, actor_id=actor_id, action="subject_updated", entity_type="subject", entity_id=str(obj.id), details=",".join(data.keys()))
    _commit_or_conflict(db, "Subject code already exists")
    db.refresh(obj)
    return obj


def delete_subject(db: Session, obj_id: int, *, actor_id: str | None = None) -> dict:
    obj = _get_or_404(db, Subject, obj_id, "Subject")
    obj.is_active = False
    db.add(obj)
    _audit(db, actor_id=actor_id, action="subject_deactivated", entity_type="subject", entity_id=str(obj.id))
    db.commit()
    return {"status": "deactivated", "id": obj_id}


# -------------------- Practicals --------------------

def list_practicals(db: Session) -> list[Practical]:
    return db.query(Practical).order_by(Practical.id.asc()).all()


def create_practical(db: Session, payload, *, actor_id: str | None = None) -> Practical:
    _require_fk(db, Subject, payload.subject_id, "subject_id")
    obj = Practical(
        subject_id=payload.subject_id,
        code=payload.code.strip().upper(),
        title=payload.title.strip(),
        description=payload.description,
        is_active=payload.is_active,
    )
    db.add(obj)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Practical code already exists") from exc
    _audit(db, actor_id=actor_id, action="practical_created", entity_type="practical", entity_id=str(obj.id), details=obj.code)
    db.commit()
    db.refresh(obj)
    return obj


def update_practical(db: Session, obj_id: int, payload, *, actor_id: str | None = None) -> Practical:
    obj = _get_or_404(db, Practical, obj_id, "Practical")
    data = payload.model_dump(exclude_unset=True)
    if "subject_id" in data and data["subject_id"] is not None:
        _require_fk(db, Subject, data["subject_id"], "subject_id")
    if "code" in data and data["code"] is not None:
        data["code"] = data["code"].strip().upper()
    if "title" in data and data["title"] is not None:
        data["title"] = data["title"].strip()
    for k, v in data.items():
        setattr(obj, k, v)
    db.add(obj)
    _audit(db, actor_id=actor_id, action="practical_updated", entity_type="practical", entity_id=str(obj.id), details=",".join(data.keys()))
    _commit_or_conflict(db, "Practical code already exists")
    db.refresh(obj)
    return obj


def delete_practical(db: Session, obj_id: int, *, actor_id: str | None = None) -> dict:
    obj = _get_or_404(db, Practical, obj_id, "Practical")
    obj.is_active = False
    db.add(obj)
    _audit(db, actor_id=actor_id, action="practical_deactivated", entity_type="practical", entity_id=str(obj.id))
    db.commit()
    return {"status": "deactivated", "id": obj_id}


# -------------------- Faculty Assignments --------------------

def list_faculty_assignments(db: Session) -> list[FacultyAssignment]:
    return db.query(FacultyAssignment).order_by(FacultyAssignment.id.asc()).all()


def create_faculty_assignment(db: Session, payload, *, actor_id: str | None = None) -> FacultyAssignment:
    _require_fk(db, User, payload.user_id, "user_id")
    _require_fk(db, ClassSection, payload.class_section_id, "class_section_id")
    _require_fk(db, AcademicYear, payload.academic_year_id, "academic_year_id")
    _require_fk(db, Subject, payload.subject_id, "subject_id")
    _require_fk(db, Practical, payload.practical_id, "practical_id")
    obj = FacultyAssignment(
        user_id=payload.user_id,
        class_section_id=payload.class_section_id,
        subject_id=payload.subject_id,
        practical_id=payload.practical_id,
        academic_year_id=payload.academic_year_id,
        is_active=payload.is_active,
    )
    db.add(obj)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Faculty assignment already exists") from exc
    _audit(db, actor_id=actor_id, action="faculty_assignment_created", entity_type="faculty_assignment", entity_id=str(obj.id))
    db.commit()
    db.refresh(obj)
    return obj


def update_faculty_assignment(db: Session, obj_id: int, payload, *, actor_id: str | None = None) -> FacultyAssignment:
    obj = _get_or_404(db, FacultyAssignment, obj_id, "Faculty assignment")
    data = payload.model_dump(exclude_unset=True)
    if "user_id" in data and data["user_id"] is not None:
        _require_fk(db, User, data["user_id"], "user_id")
    if "class_section_id" in data and data["class_section_id"] is not None:
        _require_fk(db, ClassSection, data["class_section_id"], "class_section_id")
    if "academic_year_id" in data and data["academic_year_id"] is not None:
        _require_fk(db, AcademicYear, data["academic_year_id"], "academic_year_id")
    if "subject_id" in data:
        _require_fk(db, Subject, data["subject_id"], "subject_id")
    if "practical_id" in data:
        _require_fk(db, Practical, data["practical_id"], "practical_id")
    for k, v in data.items():
        setattr(obj, k, v)
    db.add(obj)
    _audit(db, actor_id=actor_id, action="faculty_assignment_updated", entity_type="faculty_assignment", entity_id=str(obj.id), details=",".join(data.keys()))
    _commit_or_conflict(db, "Faculty assignment already exists")
    db.refresh(obj)
    return obj


def delete_faculty_assignment(db: Session, obj_id: int, *, actor_id: str | None = None) -> dict:
    obj = _get_or_404(db, FacultyAssignment, obj_id, "Faculty assignment")
    obj.is_active = False
    db.add(obj)
    _audit(db, actor_id=actor_id, action="faculty_assignment_deactivated", entity_type="faculty_assignment", entity_id=str(obj.id))
    db.commit()
    return {"status": "deactivated", "id": obj_id}


# -------------------- Timetable --------------------

def _validate_time_range(start_time: str, end_time: str) -> None:
    if start_time >= end_time:
        raise HTTPException(status_code=400, detail="start_time must be before end_time")


def list_timetable(db: Session) -> list[TimetableEntry]:
    return db.query(TimetableEntry).order_by(TimetableEntry.id.asc()).all()


def create_timetable_entry(db: Session, payload, *, actor_id: str | None = None) -> TimetableEntry:
    _require_fk(db, ClassSection, payload.class_section_id, "class_section_id")
    _require_fk(db, Subject, payload.subject_id, "subject_id")
    _require_fk(db, Practical, payload.practical_id, "practical_id")
    _require_fk(db, User, payload.faculty_user_id, "faculty_user_id")
    _validate_time_range(payload.start_time, payload.end_time)
    obj = TimetableEntry(
        class_section_id=payload.class_section_id,
        subject_id=payload.subject_id,
        practical_id=payload.practical_id,
        faculty_user_id=payload.faculty_user_id,
        day_of_week=payload.day_of_week,
        start_time=payload.start_time,
        end_time=payload.end_time,
        lab_id=payload.lab_id,
        is_active=payload.is_active,
    )
    db.add(obj)
    db.flush()
    _audit(db, actor_id=actor_id, action="timetable_created", entity_type="timetable_entry", entity_id=str(obj.id))
    db.commit()
    db.refresh(obj)
    return obj


def update_timetable_entry(db: Session, obj_id: int, payload, *, actor_id: str | None = None) -> TimetableEntry:
    obj = _get_or_404(db, TimetableEntry, obj_id, "Timetable entry")
    data = payload.model_dump(exclude_unset=True)
    if "class_section_id" in data and data["class_section_id"] is not None:
        _require_fk(db, ClassSection, data["class_section_id"], "class_section_id")
    if "subject_id" in data and data["subject_id"] is not None:
        _require_fk(db, Subject, data["subject_id"], "subject_id")
    if "practical_id" in data:
        _require_fk(db, Practical, data["practical_id"], "practical_id")
    if "faculty_user_id" in data:
        _require_fk(db, User, data["faculty_user_id"], "faculty_user_id")
    for k, v in data.items():
        setattr(obj, k, v)
    _validate_time_range(obj.start_time, obj.end_time)
    db.add(obj)
    _audit(db, actor_id=actor_id, action="timetable_updated", entity_type="timetable_entry", entity_id=str(obj.id), details=",".join(data.keys()))
    _commit_or_conflict(db, "Timetable update conflict")
    db.refresh(obj)
    return obj


def delete_timetable_entry(db: Session, obj_id: int, *, actor_id: str | None = None) -> dict:
    obj = _get_or_404(db, TimetableEntry, obj_id, "Timetable entry")
    obj.is_active = False
    db.add(obj)
    _audit(db, actor_id=actor_id, action="timetable_deactivated", entity_type="timetable_entry", entity_id=str(obj.id))
    db.commit()
    return {"status": "deactivated", "id": obj_id}


def find_timetable_clashes(db: Session, *, lab_id: str | None = None) -> list[dict]:
    """Pairwise overlaps among active timetable entries.

    One record per clash type per pair: ``lab`` (same lab), ``faculty``
    (same faculty member) and ``class`` (same class section). Entries
    with no lab are treated as belonging to the configured lab. Touching
    slots (one ends exactly when the other starts) do not clash.
    """
    entries = db.query(TimetableEntry).filter(TimetableEntry.is_active.is_(True)).order_by(TimetableEntry.id.asc()).all()
    if lab_id:
        entries = [e for e in entries if not e.lab_id or e.lab_id == lab_id]

    def effective_lab(entry: TimetableEntry) -> str:
        return entry.lab_id or settings.lab_id

    clashes: list[dict] = []
    for i, a in enumerate(entries):
        for b in entries[i + 1:]:
            if a.day_of_week != b.day_of_week:
                continue
            if not (a.start_time < b.end_time and b.start_time < a.end_time):
                continue
            day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            base = {
                "day_of_week": a.day_of_week,
                "day_name": day_names[a.day_of_week] if 0 <= a.day_of_week <= 6 else str(a.day_of_week),
                "entry_ids": [a.id, b.id],
                "time_a": f"{a.start_time}-{a.end_time}",
                "time_b": f"{b.start_time}-{b.end_time}",
            }
            if effective_lab(a) == effective_lab(b):
                clashes.append({**base, "type": "lab", "message": f"Same lab '{effective_lab(a)}' booked twice on {base['day_name']} ({base['time_a']} vs {base['time_b']})."})
            if a.faculty_user_id is not None and a.faculty_user_id == b.faculty_user_id:
                clashes.append({**base, "type": "faculty", "message": f"Same faculty member booked twice on {base['day_name']} ({base['time_a']} vs {base['time_b']})."})
            if a.class_section_id == b.class_section_id:
                clashes.append({**base, "type": "class", "message": f"Same class section booked twice on {base['day_name']} ({base['time_a']} vs {base['time_b']})."})
    return clashes


TIMETABLE_REQUIRED_COLUMNS = {
    "day_of_week",
    "start_time",
    "end_time",
    "department_code",
    "year_number",
    "semester_number",
    "section",
    "subject_code",
}


def _normalize_header(name: str) -> str:
    return str(name or "").strip().lower().replace(" ", "_")


def _parse_timetable_rows(filename: str, content: bytes) -> list[dict[str, str]]:
    name = (filename or "").lower()
    if name.endswith(".xlsx"):
        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        ws = wb.active
        rows_iter = ws.iter_rows(values_only=True)
        try:
            header_row = next(rows_iter)
        except StopIteration as exc:
            raise HTTPException(status_code=400, detail="XLSX file is empty") from exc
        headers = [_normalize_header(str(h or "")) for h in header_row]
        missing = TIMETABLE_REQUIRED_COLUMNS - set(headers)
        if missing:
            raise HTTPException(status_code=400, detail=f"Missing required columns: {sorted(missing)}")
        rows = []
        for raw in rows_iter:
            values = {
                headers[i]: ("" if i >= len(raw) or raw[i] is None else str(raw[i]).strip())
                for i in range(len(headers))
                if headers[i]
            }
            if any(values.values()):
                rows.append(values)
        wb.close()
        return rows
    text = content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise HTTPException(status_code=400, detail="CSV file has no header row")
    headers = [_normalize_header(h) for h in reader.fieldnames]
    missing = TIMETABLE_REQUIRED_COLUMNS - set(headers)
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required columns: {sorted(missing)}")
    rows = []
    for raw in reader:
        values = {_normalize_header(k): (v or "").strip() for k, v in raw.items() if k is not None}
        if any(values.values()):
            rows.append(values)
    return rows


def import_timetable(db: Session, *, filename: str, content: bytes, actor_id: str | None = None) -> dict:
    """Import timetable rows (CSV/XLSX).

    Columns: day_of_week (0=Mon..6=Sun), start_time, end_time,
    department_code, year_number, semester_number, section, subject_code,
    optional practical_code, faculty_username, lab_id.
    Department/semester/class/subject/practical/faculty must already
    exist (create master data first, as with student import).
    """
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    rows = _parse_timetable_rows(filename, content)
    created = updated = 0
    errors: list[dict] = []

    for idx, row in enumerate(rows, start=2):
        nested = db.begin_nested()
        try:
            day = int(float(row.get("day_of_week") or ""))
            if not 0 <= day <= 6:
                raise ValueError("day_of_week must be 0-6 (0=Monday)")
            year_number = int(float(row.get("year_number") or ""))
            semester_number = int(float(row.get("semester_number") or ""))
            start_time = (row.get("start_time") or "").strip()
            end_time = (row.get("end_time") or "").strip()
            _validate_time_range(start_time, end_time)

            dept_code = (row.get("department_code") or "").strip().upper()
            dept = db.query(Department).filter(Department.code == dept_code).first()
            if dept is None:
                raise ValueError(f"Unknown department_code: {dept_code}")

            semesters = (
                db.query(Semester, AcademicYear)
                .join(AcademicYear, AcademicYear.id == Semester.academic_year_id)
                .filter(Semester.semester_number == semester_number)
                .order_by(AcademicYear.start_year.desc(), Semester.id.desc())
                .all()
            )
            section = None
            for sem, _yr in semesters:
                candidate = (
                    db.query(ClassSection)
                    .filter(
                        ClassSection.department_id == dept.id,
                        ClassSection.semester_id == sem.id,
                        ClassSection.year_number == year_number,
                        ClassSection.name == (row.get("section") or "").strip(),
                    )
                    .first()
                )
                if candidate is not None:
                    section = candidate
                    break
            if section is None:
                raise ValueError("Class section not found for department/year/semester/section")

            subject_code = (row.get("subject_code") or "").strip().upper()
            subject = db.query(Subject).filter(Subject.code == subject_code).first()
            if subject is None:
                raise ValueError(f"Unknown subject_code: {subject_code}")

            practical = None
            practical_code = (row.get("practical_code") or "").strip()
            if practical_code:
                practical = db.query(Practical).filter(Practical.code == practical_code).first()
                if practical is None:
                    raise ValueError(f"Unknown practical_code: {practical_code}")

            faculty_user = None
            faculty_username = (row.get("faculty_username") or "").strip()
            if faculty_username:
                faculty_user = db.query(User).filter(User.username == faculty_username).first()
                if faculty_user is None:
                    raise ValueError(f"Unknown faculty_username: {faculty_username}")

            lab_id = (row.get("lab_id") or "").strip() or None
            existing = (
                db.query(TimetableEntry)
                .filter(
                    TimetableEntry.class_section_id == section.id,
                    TimetableEntry.subject_id == subject.id,
                    TimetableEntry.practical_id == (practical.id if practical else None),
                    TimetableEntry.faculty_user_id == (faculty_user.id if faculty_user else None),
                    TimetableEntry.day_of_week == day,
                    TimetableEntry.start_time == start_time,
                    TimetableEntry.end_time == end_time,
                )
                .first()
            )
            if existing is None:
                db.add(
                    TimetableEntry(
                        class_section_id=section.id,
                        subject_id=subject.id,
                        practical_id=practical.id if practical else None,
                        faculty_user_id=faculty_user.id if faculty_user else None,
                        day_of_week=day,
                        start_time=start_time,
                        end_time=end_time,
                        lab_id=lab_id,
                        is_active=True,
                    )
                )
                created += 1
            else:
                existing.lab_id = lab_id
                existing.is_active = True
                db.add(existing)
                updated += 1
            db.flush()
            nested.commit()
        except HTTPException:
            nested.rollback()
            raise
        except Exception as exc:
            nested.rollback()
            errors.append({"row": idx, "error": str(exc)})

    _audit(db, actor_id=actor_id, action="timetable_imported", entity_type="timetable_entry", entity_id=None, details=f"created={created};updated={updated};errors={len(errors)}")
    db.commit()
    return {"created": created, "updated": updated, "skipped": len(errors), "errors": errors}


# ---------------------------------------------------------------------------
# Semester activation and rollover (Phase 7)
# ---------------------------------------------------------------------------

def activate_semester(db: Session, semester_id: int, *, actor_id: str | None = None) -> Semester:
    """Make one semester active within its academic year (others deactivated)."""
    target = _get_or_404(db, Semester, semester_id, "Semester")
    siblings = (
        db.query(Semester)
        .filter(
            Semester.academic_year_id == target.academic_year_id,
            Semester.id != target.id,
        )
        .all()
    )
    for sem in siblings:
        if sem.is_active:
            sem.is_active = False
            db.add(sem)
    target.is_active = True
    db.add(target)
    _audit(
        db,
        actor_id=actor_id,
        action="semester_activated",
        entity_type="semester",
        entity_id=str(target.id),
        details=f"semester_number={target.semester_number};academic_year_id={target.academic_year_id}",
    )
    db.commit()
    db.refresh(target)
    return target


def get_active_semester(db: Session) -> Semester | None:
    """Latest active semester (latest academic year first)."""
    return (
        db.query(Semester)
        .join(AcademicYear, AcademicYear.id == Semester.academic_year_id)
        .filter(Semester.is_active.is_(True))
        .order_by(AcademicYear.start_year.desc(), Semester.semester_number.desc())
        .first()
    )


def rollover_semester(
    db: Session,
    *,
    from_semester_id: int,
    to_semester_id: int,
    copy_assignments: bool = True,
    copy_enrollments: bool = True,
    copy_timetable: bool = True,
    actor_id: str | None = None,
) -> dict:
    """Copy classes (and optionally assignments/enrollments/timetable)
    from one semester to another. Source history is never modified.
    Idempotent: existing target rows are skipped."""
    if from_semester_id == to_semester_id:
        raise HTTPException(status_code=400, detail="Source and target semesters must differ")
    source = _get_or_404(db, Semester, from_semester_id, "Source semester")
    target = _get_or_404(db, Semester, to_semester_id, "Target semester")

    counts = {"sections_created": 0, "sections_skipped": 0, "assignments_created": 0,
              "enrollments_created": 0, "timetable_created": 0}
    section_map: dict[int, ClassSection] = {}

    source_sections = db.query(ClassSection).filter(ClassSection.semester_id == source.id).all()
    for section in source_sections:
        existing = (
            db.query(ClassSection)
            .filter(
                ClassSection.department_id == section.department_id,
                ClassSection.semester_id == target.id,
                ClassSection.year_number == section.year_number,
                ClassSection.name == section.name,
            )
            .first()
        )
        if existing is None:
            existing = ClassSection(
                department_id=section.department_id,
                semester_id=target.id,
                name=section.name,
                year_number=section.year_number,
                is_active=True,
            )
            db.add(existing)
            db.flush()
            counts["sections_created"] += 1
        else:
            counts["sections_skipped"] += 1
        section_map[section.id] = existing

    if copy_assignments:
        source_assignments = (
            db.query(FacultyAssignment)
            .filter(FacultyAssignment.class_section_id.in_([s.id for s in source_sections]))
            .all()
        ) if source_sections else []
        for assignment in source_assignments:
            target_section = section_map[assignment.class_section_id]
            exists = (
                db.query(FacultyAssignment)
                .filter(
                    FacultyAssignment.user_id == assignment.user_id,
                    FacultyAssignment.class_section_id == target_section.id,
                    FacultyAssignment.subject_id == assignment.subject_id,
                    FacultyAssignment.practical_id == assignment.practical_id,
                    FacultyAssignment.academic_year_id == target.academic_year_id,
                )
                .first()
            )
            if exists is None:
                db.add(
                    FacultyAssignment(
                        user_id=assignment.user_id,
                        class_section_id=target_section.id,
                        subject_id=assignment.subject_id,
                        practical_id=assignment.practical_id,
                        academic_year_id=target.academic_year_id,
                        is_active=True,
                    )
                )
                db.flush()
                counts["assignments_created"] += 1

    if copy_enrollments:
        source_enrollments = (
            db.query(StudentEnrollment)
            .filter(
                StudentEnrollment.semester_id == source.id,
                StudentEnrollment.status == "active",
            )
            .all()
        )
        for enrollment in source_enrollments:
            target_section = section_map.get(enrollment.class_section_id)
            if target_section is None:
                continue
            exists = (
                db.query(StudentEnrollment)
                .filter(
                    StudentEnrollment.student_id == enrollment.student_id,
                    StudentEnrollment.academic_year_id == target.academic_year_id,
                    StudentEnrollment.semester_id == target.id,
                    StudentEnrollment.class_section_id == target_section.id,
                )
                .first()
            )
            if exists is None:
                db.add(
                    StudentEnrollment(
                        student_id=enrollment.student_id,
                        academic_year_id=target.academic_year_id,
                        semester_id=target.id,
                        class_section_id=target_section.id,
                        status="active",
                    )
                )
                db.flush()
                counts["enrollments_created"] += 1

    if copy_timetable:
        source_entries = (
            db.query(TimetableEntry)
            .filter(TimetableEntry.class_section_id.in_([s.id for s in source_sections]))
            .all()
        ) if source_sections else []
        for entry in source_entries:
            target_section = section_map[entry.class_section_id]
            exists = (
                db.query(TimetableEntry)
                .filter(
                    TimetableEntry.class_section_id == target_section.id,
                    TimetableEntry.subject_id == entry.subject_id,
                    TimetableEntry.practical_id == entry.practical_id,
                    TimetableEntry.faculty_user_id == entry.faculty_user_id,
                    TimetableEntry.day_of_week == entry.day_of_week,
                    TimetableEntry.start_time == entry.start_time,
                    TimetableEntry.end_time == entry.end_time,
                )
                .first()
            )
            if exists is None:
                db.add(
                    TimetableEntry(
                        class_section_id=target_section.id,
                        subject_id=entry.subject_id,
                        practical_id=entry.practical_id,
                        faculty_user_id=entry.faculty_user_id,
                        day_of_week=entry.day_of_week,
                        start_time=entry.start_time,
                        end_time=entry.end_time,
                        lab_id=entry.lab_id,
                        is_active=True,
                    )
                )
                db.flush()
                counts["timetable_created"] += 1

    _audit(
        db,
        actor_id=actor_id,
        action="semester_rollover",
        entity_type="semester",
        entity_id=str(target.id),
        details=f"from_semester={source.id};" + ";".join(f"{k}={v}" for k, v in counts.items()),
    )
    db.commit()
    return {
        "from_semester_id": source.id,
        "to_semester_id": target.id,
        **counts,
    }
