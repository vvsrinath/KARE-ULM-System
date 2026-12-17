"""Semester package export/import (round-trip).

Export writes one workbook: Semester, ClassSections, Subjects,
Practicals, FacultyAssignments, Timetable, Enrollments.
Import recreates/upserts the same structure (optionally into a new
academic year / semester number via overrides) and is idempotent:
re-importing the same workbook updates instead of duplicating.
Historical source data is never touched by import.
"""

from __future__ import annotations

import csv
import io
from types import SimpleNamespace

from fastapi import HTTPException
from openpyxl import Workbook, load_workbook
from sqlalchemy.orm import Session

from app.models.academic import (
    AcademicYear,
    ClassSection,
    Department,
    FacultyAssignment,
    Practical,
    Semester,
    Student,
    StudentEnrollment,
    Subject,
    TimetableEntry,
)
from app.models.system import AuditLog
from app.models.user import User
from app.services import academic_service, student_service

_XLSX_MEDIA = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _audit(db: Session, *, actor_id: str | None, action: str, details: str | None = None) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type="semester", entity_id=None, details=details))


def _normalize_header(name) -> str:
    return str(name or "").strip().lower().replace(" ", "_")


def _style(ws) -> None:
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    fill = PatternFill("solid", fgColor="0F2F66")
    font = Font(color="FFFFFF", bold=True)
    for cell in ws[1]:
        cell.fill = fill
        cell.font = font
    for column in ws.columns:
        max_len = max((len(str(c.value)) if c.value is not None else 0) for c in column)
        ws.column_dimensions[get_column_letter(column[0].column)].width = min(max(12, max_len + 2), 50)


def export_semester_package(db: Session, semester_id: int) -> bytes:
    semester = db.get(Semester, semester_id)
    if semester is None:
        raise HTTPException(status_code=404, detail="Semester not found")
    year = db.get(AcademicYear, semester.academic_year_id)
    sections = db.query(ClassSection).filter(ClassSection.semester_id == semester.id).order_by(ClassSection.id.asc()).all()
    dept_by_id = {d.id: d for d in db.query(Department).all()}
    section_ids = [s.id for s in sections]

    wb = Workbook()
    ws = wb.active
    ws.title = "Semester"
    ws.append(["academic_year_name", "start_year", "end_year", "semester_number", "semester_name"])
    ws.append([year.name if year else "", year.start_year if year else "", year.end_year if year else "", semester.semester_number, semester.name])
    _style(ws)

    ws = wb.create_sheet("ClassSections")
    ws.append(["department_code", "department_name", "year_number", "section"])
    for s in sections:
        dept = dept_by_id.get(s.department_id)
        ws.append([dept.code if dept else "", dept.name if dept else "", s.year_number, s.name])
    _style(ws)

    assignments = (
        db.query(FacultyAssignment).filter(FacultyAssignment.class_section_id.in_(section_ids)).all()
        if section_ids else []
    )
    timetable = (
        db.query(TimetableEntry).filter(TimetableEntry.class_section_id.in_(section_ids)).all()
        if section_ids else []
    )
    subject_ids = {a.subject_id for a in assignments} | {t.subject_id for t in timetable}
    practical_ids = {a.practical_id for a in assignments if a.practical_id} | {t.practical_id for t in timetable if t.practical_id}

    ws = wb.create_sheet("Subjects")
    ws.append(["code", "name", "department_code"])
    for subject in db.query(Subject).filter(Subject.id.in_(subject_ids)).order_by(Subject.code.asc()).all() if subject_ids else []:
        dept = dept_by_id.get(subject.department_id) if subject.department_id else None
        ws.append([subject.code, subject.name, dept.code if dept else ""])
    _style(ws)

    ws = wb.create_sheet("Practicals")
    ws.append(["code", "title", "subject_code", "description"])
    subject_by_id = {s.id: s for s in db.query(Subject).all()}
    for practical in db.query(Practical).filter(Practical.id.in_(practical_ids)).order_by(Practical.code.asc()).all() if practical_ids else []:
        subj = subject_by_id.get(practical.subject_id)
        ws.append([practical.code, practical.title, subj.code if subj else "", practical.description or ""])
    _style(ws)

    section_by_id = {s.id: s for s in sections}
    user_by_id = {u.id: u for u in db.query(User).all()}
    ws = wb.create_sheet("FacultyAssignments")
    ws.append(["faculty_username", "department_code", "year_number", "semester_number", "section", "subject_code", "practical_code"])
    for a in assignments:
        section = section_by_id.get(a.class_section_id)
        dept = dept_by_id.get(section.department_id) if section else None
        subj = subject_by_id.get(a.subject_id)
        prac = db.get(Practical, a.practical_id) if a.practical_id else None
        user = user_by_id.get(a.user_id)
        ws.append([
            user.username if user else "",
            dept.code if dept else "",
            section.year_number if section else "",
            semester.semester_number,
            section.name if section else "",
            subj.code if subj else "",
            prac.code if prac else "",
        ])
    _style(ws)

    ws = wb.create_sheet("Timetable")
    ws.append(["day_of_week", "start_time", "end_time", "department_code", "year_number", "semester_number", "section", "subject_code", "practical_code", "faculty_username", "lab_id"])
    for t in timetable:
        section = section_by_id.get(t.class_section_id)
        dept = dept_by_id.get(section.department_id) if section else None
        subj = subject_by_id.get(t.subject_id)
        prac = db.get(Practical, t.practical_id) if t.practical_id else None
        user = user_by_id.get(t.faculty_user_id) if t.faculty_user_id else None
        ws.append([
            t.day_of_week, t.start_time, t.end_time,
            dept.code if dept else "",
            section.year_number if section else "",
            semester.semester_number,
            section.name if section else "",
            subj.code if subj else "",
            prac.code if prac else "",
            user.username if user else "",
            t.lab_id or "",
        ])
    _style(ws)

    ws = wb.create_sheet("Enrollments")
    ws.append(["register_no", "full_name", "email", "department_code", "year_number", "semester_number", "section"])
    enrollments = (
        db.query(StudentEnrollment, Student, ClassSection)
        .join(Student, Student.id == StudentEnrollment.student_id)
        .join(ClassSection, ClassSection.id == StudentEnrollment.class_section_id)
        .filter(StudentEnrollment.semester_id == semester.id)
        .order_by(Student.register_no.asc())
        .all()
    )
    for enrollment, student, section in enrollments:
        dept = dept_by_id.get(section.department_id)
        ws.append([
            student.register_no,
            student.full_name,
            student.email or "",
            dept.code if dept else "",
            section.year_number,
            semester.semester_number,
            section.name,
        ])
    _style(ws)

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def _read_sheet(wb, wanted: str) -> list[dict]:
    for ws in wb.worksheets:
        if _normalize_header(ws.title) != wanted:
            continue
        rows_iter = ws.iter_rows(values_only=True)
        try:
            header_row = next(rows_iter)
        except StopIteration:
            return []
        headers = [_normalize_header(h) for h in header_row]
        rows = []
        for raw in rows_iter:
            values = {
                headers[i]: ("" if i >= len(raw) or raw[i] is None else str(raw[i]).strip())
                for i in range(len(headers))
                if headers[i]
            }
            if any(values.values()):
                rows.append(values)
        return rows
    return []


def _csv_bytes(headers: list[str], rows: list[dict]) -> bytes:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=headers)
    writer.writeheader()
    for row in rows:
        writer.writerow({h: row.get(h, "") for h in headers})
    return buffer.getvalue().encode("utf-8")


def import_semester_package(
    db: Session,
    *,
    content: bytes,
    actor_id: str | None = None,
    new_academic_year_name: str | None = None,
    new_start_year: int | None = None,
    new_end_year: int | None = None,
    new_semester_number: int | None = None,
) -> dict:
    try:
        wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read this Excel file: {exc}") from exc

    counts: dict[str, dict] = {}
    errors: list[dict] = []

    def sheet_count(name: str) -> dict:
        entry = {"created": 0, "updated": 0, "skipped": 0, "errors": 0}
        counts[name] = entry
        return entry

    # --- Semester + academic year -------------------------------------------
    sem_rows = _read_sheet(wb, "semester")
    if not sem_rows:
        wb.close()
        raise HTTPException(status_code=400, detail="Workbook has no Semester sheet")
    first = sem_rows[0]
    year_name = (new_academic_year_name or first.get("academic_year_name") or "").strip()
    if not year_name:
        wb.close()
        raise HTTPException(status_code=400, detail="Semester sheet needs academic_year_name")
    try:
        start_year = new_start_year if new_start_year is not None else int(float(first.get("start_year") or 0))
        end_year = new_end_year if new_end_year is not None else int(float(first.get("end_year") or 0))
        semester_number = new_semester_number if new_semester_number is not None else int(float(first.get("semester_number") or 0))
    except ValueError as exc:
        wb.close()
        raise HTTPException(status_code=400, detail="Semester sheet year/semester numbers must be integers") from exc
    semester_name = (first.get("semester_name") or f"Semester {semester_number}").strip()

    year = db.query(AcademicYear).filter(AcademicYear.name == year_name).first()
    if year is None:
        year = AcademicYear(name=year_name, start_year=start_year, end_year=end_year, is_active=True)
        db.add(year)
        db.flush()
    semester = (
        db.query(Semester)
        .filter(Semester.academic_year_id == year.id, Semester.semester_number == semester_number)
        .first()
    )
    if semester is None:
        semester = Semester(
            academic_year_id=year.id,
            name=semester_name,
            semester_number=semester_number,
            is_active=True,
        )
        db.add(semester)
        db.flush()
    db.commit()

    # --- Departments + class sections ---------------------------------------
    section_counts = sheet_count("ClassSections")
    for row in _read_sheet(wb, "classsections"):
        nested = db.begin_nested()
        try:
            code = (row.get("department_code") or "").strip().upper()
            if not code:
                raise ValueError("department_code is required")
            dept = db.query(Department).filter(Department.code == code).first()
            if dept is None:
                dept = Department(code=code, name=(row.get("department_name") or code).strip() or code, is_active=True)
                db.add(dept)
                db.flush()
            year_number = int(float(row.get("year_number") or ""))
            section_name = (row.get("section") or "").strip()
            existing = (
                db.query(ClassSection)
                .filter(
                    ClassSection.department_id == dept.id,
                    ClassSection.semester_id == semester.id,
                    ClassSection.year_number == year_number,
                    ClassSection.name == section_name,
                )
                .first()
            )
            if existing is None:
                db.add(
                    ClassSection(
                        department_id=dept.id,
                        semester_id=semester.id,
                        name=section_name,
                        year_number=year_number,
                        is_active=True,
                    )
                )
                section_counts["created"] += 1
            else:
                section_counts["skipped"] += 1
            nested.commit()
        except Exception as exc:
            nested.rollback()
            section_counts["errors"] += 1
            errors.append({"sheet": "ClassSections", "error": str(exc)})

    # --- Subjects + practicals ------------------------------------------------
    subject_counts = sheet_count("Subjects")
    for row in _read_sheet(wb, "subjects"):
        nested = db.begin_nested()
        try:
            code = (row.get("code") or "").strip().upper()
            name = (row.get("full_name") or row.get("name") or "").strip()
            # Exported header is "name"; tolerate a "full_name" variant too.
            if not code or not name:
                raise ValueError("subject code and name are required")
            dept = None
            dept_code = (row.get("department_code") or "").strip().upper()
            if dept_code:
                dept = db.query(Department).filter(Department.code == dept_code).first()
                if dept is None:
                    dept = Department(code=dept_code, name=dept_code, is_active=True)
                    db.add(dept)
                    db.flush()
            existing = db.query(Subject).filter(Subject.code == code).first()
            if existing is None:
                db.add(Subject(code=code, name=name, department_id=dept.id if dept else None, is_active=True))
                subject_counts["created"] += 1
            else:
                existing.name = name
                if dept is not None:
                    existing.department_id = dept.id
                db.add(existing)
                subject_counts["updated"] += 1
            nested.commit()
        except Exception as exc:
            nested.rollback()
            subject_counts["errors"] += 1
            errors.append({"sheet": "Subjects", "error": str(exc)})

    practical_counts = sheet_count("Practicals")
    for row in _read_sheet(wb, "practicals"):
        nested = db.begin_nested()
        try:
            code = (row.get("code") or "").strip()
            subject_code = (row.get("subject_code") or "").strip().upper()
            subject = db.query(Subject).filter(Subject.code == subject_code).first()
            if not code or subject is None:
                raise ValueError(f"Unknown subject_code: {subject_code}")
            existing = db.query(Practical).filter(Practical.code == code).first()
            if existing is None:
                db.add(
                    Practical(
                        subject_id=subject.id,
                        code=code,
                        title=(row.get("title") or code).strip() or code,
                        description=(row.get("description") or "").strip() or None,
                        is_active=True,
                    )
                )
                practical_counts["created"] += 1
            else:
                practical_counts["skipped"] += 1
            nested.commit()
        except Exception as exc:
            nested.rollback()
            practical_counts["errors"] += 1
            errors.append({"sheet": "Practicals", "error": str(exc)})

    # --- Faculty assignments ---------------------------------------------------
    assign_counts = sheet_count("FacultyAssignments")
    for row in _read_sheet(wb, "facultyassignments"):
        nested = db.begin_nested()
        try:
            username = (row.get("faculty_username") or "").strip()
            faculty = db.query(User).filter(User.username == username).first()
            if faculty is None:
                raise ValueError(f"Unknown faculty_username: {username}")
            dept = db.query(Department).filter(Department.code == (row.get("department_code") or "").strip().upper()).first()
            section = (
                db.query(ClassSection)
                .filter(
                    ClassSection.department_id == dept.id if dept else False,
                    ClassSection.semester_id == semester.id,
                    ClassSection.year_number == int(float(row.get("year_number") or 0)),
                    ClassSection.name == (row.get("section") or "").strip(),
                )
                .first()
            )
            if section is None:
                raise ValueError("Class section not found for assignment")
            subject = db.query(Subject).filter(Subject.code == (row.get("subject_code") or "").strip().upper()).first()
            practical = None
            if (row.get("practical_code") or "").strip():
                practical = db.query(Practical).filter(Practical.code == (row.get("practical_code") or "").strip()).first()
            existing = (
                db.query(FacultyAssignment)
                .filter(
                    FacultyAssignment.user_id == faculty.id,
                    FacultyAssignment.class_section_id == section.id,
                    FacultyAssignment.subject_id == subject.id if subject else False,
                    FacultyAssignment.practical_id == practical.id if practical else None,
                    FacultyAssignment.academic_year_id == year.id,
                )
                .first()
            )
            if existing is None:
                db.add(
                    FacultyAssignment(
                        user_id=faculty.id,
                        class_section_id=section.id,
                        subject_id=subject.id if subject else None,
                        practical_id=practical.id if practical else None,
                        academic_year_id=year.id,
                        is_active=True,
                    )
                )
                assign_counts["created"] += 1
            else:
                assign_counts["skipped"] += 1
            nested.commit()
        except Exception as exc:
            nested.rollback()
            assign_counts["errors"] += 1
            errors.append({"sheet": "FacultyAssignments", "error": str(exc)})

    # --- Timetable + enrollments via existing importers -------------------------
    timetable_rows = _read_sheet(wb, "timetable")
    if timetable_rows:
        for r in timetable_rows:
            r["semester_number"] = str(semester_number)
        headers = ["day_of_week", "start_time", "end_time", "department_code", "year_number", "semester_number", "section", "subject_code", "practical_code", "faculty_username", "lab_id"]
        result = academic_service.import_timetable(
            db,
            filename="timetable.csv",
            content=_csv_bytes(headers, timetable_rows),
            actor_id=actor_id,
        )
        counts["Timetable"] = {"created": result["created"], "updated": result["updated"], "skipped": result["skipped"], "errors": len(result["errors"])}
        errors.extend({"sheet": "Timetable", **e} for e in result["errors"])

    enrollment_rows = _read_sheet(wb, "enrollments")
    if enrollment_rows:
        for r in enrollment_rows:
            r["semester_number"] = str(semester_number)
        headers = ["register_no", "full_name", "email", "department_code", "year_number", "semester_number", "section"]
        fake = SimpleNamespace(file=io.BytesIO(_csv_bytes(headers, enrollment_rows)), filename="enrollments.csv")
        result = student_service.import_students(db, fake, actor_id=actor_id)  # type: ignore[arg-type]
        counts["Enrollments"] = {"created": result.created, "updated": result.updated, "skipped": result.skipped, "errors": len(result.errors)}
        errors.extend(
            {"sheet": "Enrollments", "row": e.row, "error": e.error} for e in result.errors
        )

    wb.close()
    _audit(db, actor_id=actor_id, action="semester_package_imported", details=f"semester_id={semester.id};errors={len(errors)}")
    db.commit()
    return {
        "semester_id": semester.id,
        "academic_year_id": year.id,
        "semester_number": semester.semester_number,
        "counts": counts,
        "errors": errors,
    }
