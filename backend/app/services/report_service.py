"""Report generation services (CSV, PDF, XLSX)."""

from __future__ import annotations

import csv
import io
from datetime import date, datetime, time, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.branding import FULL_NAME, SHORT_NAME
from app.core.time import IST, format_ist, format_ist_iso, to_utc
from app.models.academic import Department, Practical, Student, StudentEnrollment
from app.models.device import StudentDevice
from app.models.operations import AttendanceEvent, Computer, PracticalSession


ATTENDANCE_HEADERS = [
    "attendance_id",
    "session_id",
    "session_title",
    "student_id",
    "register_no",
    "student_name",
    "computer_id",
    "device_id",
    "status",
    "source",
    "marked_at",
    "notes",
]


def ist_day_bounds(date_from: date | None, date_to: date | None) -> tuple[datetime | None, datetime | None]:
    """IST day boundaries as UTC instants; start inclusive, end exclusive (next IST midnight after date_to)."""
    start = to_utc(datetime.combine(date_from, time.min, tzinfo=IST)) if date_from else None
    end = (
        to_utc(datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=IST))
        if date_to
        else None
    )
    return start, end


def _attendance_rows(
    db: Session,
    session_id: int | None = None,
    *,
    date_from: date | None = None,
    date_to: date | None = None,
    class_section_id: int | None = None,
    subject_id: int | None = None,
    register_no: str | None = None,
) -> list[dict[str, str]]:
    query = (
        db.query(AttendanceEvent, PracticalSession, Student)
        .outerjoin(PracticalSession, PracticalSession.id == AttendanceEvent.session_id)
        .outerjoin(Student, Student.id == AttendanceEvent.student_id)
    )
    if session_id is not None:
        query = query.filter(AttendanceEvent.session_id == session_id)
    start_utc, end_utc = ist_day_bounds(date_from, date_to)
    if start_utc is not None:
        query = query.filter(PracticalSession.starts_at >= start_utc)
    if end_utc is not None:
        query = query.filter(PracticalSession.starts_at < end_utc)
    if subject_id is not None:
        query = query.join(Practical, Practical.id == PracticalSession.practical_id).filter(
            Practical.subject_id == subject_id
        )
    if class_section_id is not None:
        query = query.filter(
            Student.id.in_(
                db.query(StudentEnrollment.student_id)
                .filter(StudentEnrollment.class_section_id == class_section_id)
                .subquery()
            )
        )
    if register_no:
        query = query.filter(Student.register_no == register_no)
    records = query.order_by(AttendanceEvent.id.asc()).all()
    rows: list[dict[str, str]] = []
    for event, session, student in records:
        rows.append(
            {
                "attendance_id": str(event.id),
                "session_id": str(event.session_id),
                "session_title": session.title if session else "",
                "student_id": str(event.student_id),
                "register_no": student.register_no if student else "",
                "student_name": student.full_name if student else "",
                "computer_id": "" if event.computer_id is None else str(event.computer_id),
                "device_id": event.device_id or "",
                "status": event.status,
                "source": event.source,
                "marked_at": format_ist_iso(event.marked_at) if event.marked_at else "",
                "notes": event.notes or "",
            }
        )
    return rows


def attendance_csv(
    db: Session,
    *,
    session_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    class_section_id: int | None = None,
    subject_id: int | None = None,
    register_no: str | None = None,
) -> bytes:
    rows = _attendance_rows(
        db,
        session_id,
        date_from=date_from,
        date_to=date_to,
        class_section_id=class_section_id,
        subject_id=subject_id,
        register_no=register_no,
    )
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=ATTENDANCE_HEADERS)
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def attendance_pdf(
    db: Session,
    *,
    session_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    class_section_id: int | None = None,
    subject_id: int | None = None,
    register_no: str | None = None,
) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    rows = _attendance_rows(
        db,
        session_id,
        date_from=date_from,
        date_to=date_to,
        class_section_id=class_section_id,
        subject_id=subject_id,
        register_no=register_no,
    )
    styles = getSampleStyleSheet()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
        title="KARE ULM Attendance Report",
        author=SHORT_NAME,
    )

    story = [
        Paragraph(FULL_NAME, styles["Title"]),
        Paragraph("Attendance Report", styles["Heading2"]),
        Paragraph(
            f"Generated: {format_ist(datetime.now(timezone.utc))} IST"
            + (f" | Session ID: {session_id}" if session_id is not None else " | All sessions"),
            styles["Normal"],
        ),
        Spacer(1, 6 * mm),
    ]

    headers = ["Session", "Student", "Register No", "Computer", "Status", "Source", "Marked At"]
    table_data = [headers]
    for row in rows:
        table_data.append(
            [
                row["session_id"] or "-",
                (row["student_name"] or row["student_id"])[:36],
                row["register_no"] or "-",
                row["computer_id"] or "-",
                row["status"],
                row["source"],
                row["marked_at"][:19].replace("T", " ") if row["marked_at"] else "-",
            ]
        )
    if len(table_data) == 1:
        table_data.append(["No attendance records", "", "", "", "", "", ""])

    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f2f66")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(f"{len(rows)} attendance record(s). Offline report generated by {SHORT_NAME}.", styles["Normal"]))
    doc.build(story)
    return buffer.getvalue()


def devices_xlsx(db: Session) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    header_fill = PatternFill("solid", fgColor="0F2F66")
    header_font = Font(color="FFFFFF", bold=True)

    ws = wb.active
    ws.title = "Devices"
    headers = [
        "device_id",
        "device_name",
        "os_info",
        "app_version",
        "lab_id",
        "status",
        "enrolled_at",
        "last_seen_at",
    ]
    ws.append(headers)
    devices = db.query(StudentDevice).order_by(StudentDevice.id.asc()).all()
    for device in devices:
        ws.append(
            [
                device.device_id,
                device.device_name,
                device.os_info or "",
                device.app_version or "",
                device.lab_id,
                device.status,
                format_ist_iso(device.enrolled_at) if device.enrolled_at else "",
                format_ist_iso(device.last_seen_at) if device.last_seen_at else "",
            ]
        )

    ws2 = wb.create_sheet("Computers")
    computers_headers = ["id", "lab_id", "name", "hostname", "ip_address", "status", "specs", "is_active"]
    ws2.append(computers_headers)
    for computer in db.query(Computer).order_by(Computer.id.asc()).all():
        ws2.append(
            [
                computer.id,
                computer.lab_id,
                computer.name,
                computer.hostname or "",
                computer.ip_address or "",
                computer.status,
                computer.specs or "",
                computer.is_active,
            ]
        )

    for sheet in (ws, ws2):
        for cell in sheet[1]:
            cell.fill = header_fill
            cell.font = header_font
        for column in sheet.columns:
            max_len = max((len(str(c.value)) if c.value is not None else 0) for c in column)
            sheet.column_dimensions[column[0].column_letter].width = min(max(12, max_len + 2), 60)

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def _style_worksheet(ws) -> None:
    from openpyxl.styles import Font, PatternFill

    fill = PatternFill("solid", fgColor="0F2F66")
    font = Font(color="FFFFFF", bold=True)
    for cell in ws[1]:
        cell.fill = fill
        cell.font = font
    for column in ws.columns:
        max_len = max((len(str(c.value)) if c.value is not None else 0) for c in column)
        from openpyxl.utils import get_column_letter

        ws.column_dimensions[get_column_letter(column[0].column)].width = min(max(12, max_len + 2), 60)


def students_xlsx(db: Session) -> bytes:
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Students"
    ws.append(["register_no", "full_name", "email", "department_code", "department_name", "is_active"])
    dept_by_id = {d.id: d for d in db.query(Department).all()}
    for student in db.query(Student).order_by(Student.register_no.asc()).all():
        dept = dept_by_id.get(student.department_id)
        ws.append(
            [
                student.register_no,
                student.full_name,
                student.email or "",
                dept.code if dept else "",
                dept.name if dept else "",
                student.is_active,
            ]
        )
    _style_worksheet(ws)

    ws2 = wb.create_sheet("Enrollments")
    ws2.append(["register_no", "academic_year", "semester_number", "class_section", "status"])
    from app.models.academic import AcademicYear, ClassSection, Semester

    rows = (
        db.query(Student, StudentEnrollment, AcademicYear, Semester, ClassSection)
        .join(StudentEnrollment, StudentEnrollment.student_id == Student.id)
        .join(AcademicYear, AcademicYear.id == StudentEnrollment.academic_year_id)
        .join(Semester, Semester.id == StudentEnrollment.semester_id)
        .join(ClassSection, ClassSection.id == StudentEnrollment.class_section_id)
        .order_by(Student.register_no.asc())
        .all()
    )
    for student, enrollment, year, semester, section in rows:
        ws2.append(
            [
                student.register_no,
                year.name,
                semester.semester_number,
                section.name,
                enrollment.status,
            ]
        )
    _style_worksheet(ws2)
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def attendance_xlsx(db: Session, **filters) -> bytes:
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Attendance"
    ws.append(ATTENDANCE_HEADERS)
    for row in _attendance_rows(db, **filters):
        ws.append([row[h] for h in ATTENDANCE_HEADERS])
    _style_worksheet(ws)
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def student_pdf(db: Session, register_no: str) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    student = db.query(Student).filter(Student.register_no == register_no).first()
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    dept = db.query(Department).filter(Department.id == student.department_id).first()
    rows = _attendance_rows(db, register_no=register_no)
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
        title="KARE ULM Student Attendance Report",
        author=SHORT_NAME,
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph(FULL_NAME, styles["Title"]),
        Paragraph("Student Attendance Report", styles["Heading2"]),
        Paragraph(
            f"Generated: {format_ist(datetime.now(timezone.utc))} IST",
            styles["Normal"],
        ),
        Spacer(1, 4 * mm),
        Paragraph(
            f"Student: {student.full_name} ({student.register_no})"
            + (f" | Department: {dept.name}" if dept else ""),
            styles["Normal"],
        ),
        Paragraph(
            "Recorded attendance: "
            + ", ".join(f"{status}={counts[status]}" for status in sorted(counts))
            + (f" | Total recorded events: {len(rows)}" if rows else " | No recorded attendance events."),
            styles["Normal"],
        ),
        Spacer(1, 6 * mm),
    ]
    table_data = [["Session", "Date (IST)", "Status", "Source", "Marked At (IST)"]]
    for row in rows:
        table_data.append(
            [
                (row["session_title"] or row["session_id"])[:40],
                row["marked_at"][:10],
                row["status"],
                row["source"],
                row["marked_at"],
            ]
        )
    if len(table_data) == 1:
        table_data.append(["No attendance records", "-", "-", "-", "-"])
    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f2f66")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(table)
    doc.build(story)
    return buffer.getvalue()
