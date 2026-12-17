"""Student and enrollment services, including CSV/XLSX import."""

from __future__ import annotations

import csv
import io
from typing import Any

from fastapi import HTTPException, UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.academic import AcademicYear, ClassSection, Department, Semester, Student, StudentEnrollment
from app.models.system import AuditLog
from app.schemas.student import StudentDetailOut, StudentEnrollmentOut, StudentImportError, StudentImportResponse, StudentOut


REQUIRED_COLUMNS = {"register_no", "full_name", "department_code", "year_number", "semester_number", "section"}
OPTIONAL_COLUMNS = {"email"}
ALL_COLUMNS = REQUIRED_COLUMNS | OPTIONAL_COLUMNS


def _audit(db: Session, *, actor_id: str | None, action: str, entity_id: str | None, details: str | None = None) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type="student", entity_id=entity_id, details=details))


def list_students(db: Session) -> list[StudentOut]:
    students = db.query(Student).order_by(Student.id.asc()).all()
    return [StudentOut.model_validate(s) for s in students]


def get_student(db: Session, student_id: int) -> StudentDetailOut:
    student = db.get(Student, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    enrollments = (
        db.query(StudentEnrollment)
        .filter(StudentEnrollment.student_id == student.id)
        .order_by(StudentEnrollment.id.asc())
        .all()
    )
    return StudentDetailOut(
        **StudentOut.model_validate(student).model_dump(),
        enrollments=[StudentEnrollmentOut.model_validate(e) for e in enrollments],
    )


def _normalize_header(name: str) -> str:
    return name.strip().lower().replace(" ", "_")


def _read_csv(content: bytes) -> list[dict[str, str]]:
    text = content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise HTTPException(status_code=400, detail="CSV file has no header row")
    headers = [_normalize_header(h) for h in reader.fieldnames]
    missing = REQUIRED_COLUMNS - set(headers)
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required columns: {sorted(missing)}")
    rows: list[dict[str, str]] = []
    for row in reader:
        normalized = {_normalize_header(k): (v or "").strip() for k, v in row.items() if k is not None}
        # skip completely empty rows
        if not any(normalized.values()):
            continue
        rows.append(normalized)
    return rows


def _read_xlsx(content: bytes) -> list[dict[str, str]]:
    from openpyxl import load_workbook

    wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    ws = wb.active
    rows_iter = ws.iter_rows(values_only=True)
    try:
        header_row = next(rows_iter)
    except StopIteration as exc:
        raise HTTPException(status_code=400, detail="XLSX file is empty") from exc
    headers = [_normalize_header(str(h or "")) for h in header_row]
    missing = REQUIRED_COLUMNS - set(headers)
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required columns: {sorted(missing)}")
    result: list[dict[str, str]] = []
    for row in rows_iter:
        values = {headers[i]: ("" if row[i] is None else str(row[i]).strip()) for i in range(min(len(headers), len(row)))}
        if not any(values.values()):
            continue
        result.append(values)
    wb.close()
    return result


def _parse_rows(filename: str, content: bytes) -> list[dict[str, str]]:
    name = (filename or "").lower()
    if name.endswith(".csv"):
        return _read_csv(content)
    if name.endswith(".xlsx"):
        return _read_xlsx(content)
    # Try CSV as fallback
    try:
        return _read_csv(content)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Unsupported file type. Upload .csv or .xlsx") from exc


def _resolve_class_section(
    db: Session, *, department_code: str, year_number: int, semester_number: int, section: str
) -> tuple[ClassSection, Semester]:
    dept = db.query(Department).filter(Department.code == department_code.upper()).first()
    if dept is None:
        raise ValueError(f"Unknown department_code: {department_code}")

    # find semesters with this number, prefer active/latest academic year
    semesters = (
        db.query(Semester, AcademicYear)
        .join(AcademicYear, AcademicYear.id == Semester.academic_year_id)
        .filter(Semester.semester_number == semester_number)
        .order_by(AcademicYear.start_year.desc(), Semester.id.desc())
        .all()
    )
    if not semesters:
        raise ValueError(f"No semester found for semester_number={semester_number}")

    # pick a semester that has a matching class section for this dept/year/section
    for sem, _ay in semesters:
        cs = (
            db.query(ClassSection)
            .filter(
                ClassSection.department_id == dept.id,
                ClassSection.semester_id == sem.id,
                ClassSection.year_number == year_number,
                ClassSection.name == section,
            )
            .first()
        )
        if cs is not None:
            return cs, sem

    # no exact section match - give helpful error
    raise ValueError(
        f"No class section found for department={department_code}, year={year_number}, "
        f"semester={semester_number}, section={section}"
    )


def import_students(db: Session, file: UploadFile, *, actor_id: str | None = None) -> StudentImportResponse:
    content = file.file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    rows = _parse_rows(file.filename or "", content)

    created = 0
    updated = 0
    skipped = 0
    errors: list[StudentImportError] = []

    for idx, row in enumerate(rows, start=2):  # header is row 1
        register_no = (row.get("register_no") or "").strip()
        full_name = (row.get("full_name") or "").strip()
        department_code = (row.get("department_code") or "").strip().upper()
        section = (row.get("section") or "").strip()
        email = (row.get("email") or "").strip() or None
        year_raw = (row.get("year_number") or "").strip()
        sem_raw = (row.get("semester_number") or "").strip()

        if not register_no or not full_name or not department_code or not section or not year_raw or not sem_raw:
            errors.append(StudentImportError(row=idx, register_no=register_no or None, error="Missing required field(s)"))
            continue
        try:
            year_number = int(float(year_raw))
            semester_number = int(float(sem_raw))
        except ValueError:
            errors.append(StudentImportError(row=idx, register_no=register_no, error="year_number and semester_number must be integers"))
            continue

        try:
            with db.begin_nested():
                class_section, semester = _resolve_class_section(
                    db,
                    department_code=department_code,
                    year_number=year_number,
                    semester_number=semester_number,
                    section=section,
                )
                dept = db.query(Department).filter(Department.code == department_code).first()
                assert dept is not None

                student = db.query(Student).filter(Student.register_no == register_no).first()
                if student is None:
                    student = Student(
                        register_no=register_no,
                        full_name=full_name,
                        email=email,
                        department_id=dept.id,
                        is_active=True,
                    )
                    db.add(student)
                    db.flush()
                    created += 1
                    action = "student_created"
                else:
                    # update basic fields; never delete history
                    student.full_name = full_name
                    student.email = email or student.email
                    student.department_id = dept.id
                    db.add(student)
                    db.flush()
                    updated += 1
                    action = "student_updated"

                _audit(db, actor_id=actor_id, action=action, entity_id=str(student.id), details=f"register_no={register_no}")

                # Provision/sync the student's sign-in account (username =
                # registration number, first password = registration number).
                from app.services.student_auth_service import ensure_linked_user

                ensure_linked_user(db, student, commit=False)

                # Append enrollment row if not exists (never delete history)
                existing_enrollment = (
                    db.query(StudentEnrollment)
                    .filter(
                        StudentEnrollment.student_id == student.id,
                        StudentEnrollment.academic_year_id == semester.academic_year_id,
                        StudentEnrollment.semester_id == semester.id,
                        StudentEnrollment.class_section_id == class_section.id,
                    )
                    .first()
                )
                if existing_enrollment is None:
                    db.add(
                        StudentEnrollment(
                            student_id=student.id,
                            academic_year_id=semester.academic_year_id,
                            semester_id=semester.id,
                            class_section_id=class_section.id,
                            status="active",
                        )
                    )
                    db.flush()
                    _audit(
                        db,
                        actor_id=actor_id,
                        action="student_enrolled",
                        entity_id=str(student.id),
                        details=f"section_id={class_section.id};semester_id={semester.id}",
                    )
                else:
                    # enrollment already exists; student may still have been updated
                    if action == "student_updated":
                        # counted as updated already; nothing extra
                        pass
                    else:
                        pass
        except ValueError as exc:
            errors.append(StudentImportError(row=idx, register_no=register_no, error=str(exc)))
        except IntegrityError as exc:
            errors.append(StudentImportError(row=idx, register_no=register_no, error="Database constraint error"))
        except Exception as exc:  # pragma: no cover - defensive
            errors.append(StudentImportError(row=idx, register_no=register_no, error=f"Unexpected error: {exc}"))

    # If a row resulted in "updated" but no new enrollment and nothing actually changed, it's still counted as updated;
    # the spec only asks for created/updated/skipped/errors counts - this is acceptable.
    # Count rows that were neither created nor updated and had no error as skipped.
    # (In our logic, every successful row is created or updated.)
    skipped = max(0, len(rows) - created - updated - len(errors))

    db.commit()
    return StudentImportResponse(created=created, updated=updated, skipped=skipped, errors=errors)


def update_student(db: Session, student_id: int, payload, *, actor_id: str | None = None) -> StudentOut:
    """Edit a student record (name/email/department/active).

    Deactivation is soft (`is_active=False`); enrollments and history
    are retained. The linked sign-in account (if any) is kept in sync.
    """
    from app.models.academic import Department as _Department

    student = db.get(Student, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    changes: list[str] = []
    if payload.full_name is not None:
        student.full_name = payload.full_name.strip()
        changes.append("full_name")
    if payload.email is not None:
        student.email = payload.email.strip() or None
        changes.append("email")
    if payload.department_id is not None:
        if db.get(_Department, payload.department_id) is None:
            raise HTTPException(status_code=400, detail="department_id not found")
        student.department_id = payload.department_id
        changes.append("department_id")
    if payload.is_active is not None:
        student.is_active = bool(payload.is_active)
        changes.append(f"is_active={bool(payload.is_active)}")
    db.add(student)
    db.flush()

    # Keep the linked login account (registration-number username) in sync.
    from app.services.student_auth_service import ensure_linked_user

    ensure_linked_user(db, student, commit=False)

    if changes:
        _audit(db, actor_id=actor_id, action="student_updated", entity_id=str(student.id), details=",".join(changes) + f";register_no={student.register_no}")
    db.commit()
    db.refresh(student)
    return StudentOut.model_validate(student)
