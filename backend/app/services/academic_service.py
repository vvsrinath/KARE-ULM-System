"""Academic master data services (CRUD + validation + audit)."""

from __future__ import annotations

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
    Subject,
    TimetableEntry,
)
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
