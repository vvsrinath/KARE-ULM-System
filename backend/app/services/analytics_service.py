"""Attendance analytics: recorded (actual) vs missing — never inferred."""

from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from app.models.academic import Practical, Student, StudentEnrollment
from app.models.operations import AttendanceEvent, ExamSession, PracticalSession, SessionStudent
from app.services.report_service import ist_day_bounds


def attendance_analytics(
    db: Session,
    *,
    date_from: date | None = None,
    date_to: date | None = None,
    class_section_id: int | None = None,
    subject_id: int | None = None,
    session_id: int | None = None,
) -> dict:
    sessions_q = db.query(PracticalSession).filter(PracticalSession.exam_mode.is_(False))
    start_utc, end_utc = ist_day_bounds(date_from, date_to)
    if start_utc is not None:
        sessions_q = sessions_q.filter(PracticalSession.starts_at >= start_utc)
    if end_utc is not None:
        sessions_q = sessions_q.filter(PracticalSession.starts_at < end_utc)
    if session_id is not None:
        sessions_q = sessions_q.filter(PracticalSession.id == session_id)
    if subject_id is not None:
        sessions_q = sessions_q.join(Practical, Practical.id == PracticalSession.practical_id).filter(
            Practical.subject_id == subject_id
        )
    sessions = sessions_q.all()
    session_ids = [s.id for s in sessions]

    expected_q = (
        db.query(SessionStudent, Student)
        .join(Student, Student.id == SessionStudent.student_id)
        .filter(SessionStudent.session_id.in_(session_ids))
    )
    if class_section_id is not None:
        expected_q = expected_q.filter(
            Student.id.in_(
                db.query(StudentEnrollment.student_id)
                .filter(StudentEnrollment.class_section_id == class_section_id)
                .subquery()
            )
        )
    expected_rows = expected_q.all()

    # Latest recorded event per (session, student) is the actual status.
    latest: dict[tuple[int, int], str] = {}
    if session_ids:
        events = (
            db.query(AttendanceEvent)
            .filter(AttendanceEvent.session_id.in_(session_ids))
            .order_by(AttendanceEvent.id.asc())
            .all()
        )
        for event in events:
            latest[(event.session_id, event.student_id)] = event.status

    by_student: dict[str, dict] = {}
    totals = {"present": 0, "absent": 0, "late": 0, "other": 0, "unmarked_missing": 0}
    for enrollment, student in expected_rows:
        row = by_student.setdefault(
            student.register_no,
            {
                "register_no": student.register_no,
                "full_name": student.full_name,
                "expected": 0,
                "present": 0,
                "absent": 0,
                "late": 0,
                "other": 0,
                "unmarked_missing": 0,
                "attendance_percent": 0.0,
            },
        )
        row["expected"] += 1
        status = latest.get((enrollment.session_id, enrollment.student_id))
        if status is None:
            row["unmarked_missing"] += 1
            totals["unmarked_missing"] += 1
        elif status in {"present", "absent", "late"}:
            row[status] += 1
            totals[status] += 1
        else:
            row["other"] += 1
            totals["other"] += 1

    for row in by_student.values():
        if row["expected"]:
            row["attendance_percent"] = round(
                (row["present"] + row["late"]) / row["expected"] * 100.0, 1
            )

    marked = totals["present"] + totals["absent"] + totals["late"] + totals["other"]
    return {
        "sessions": len(sessions),
        "expected_student_sessions": len(expected_rows),
        "actual_present": totals["present"],
        "actual_absent": totals["absent"],
        "actual_late": totals["late"],
        "actual_other": totals["other"],
        "marked": marked,
        "unmarked_missing": totals["unmarked_missing"],
        "inferred": 0,
        "note": "Unmarked means no attendance event was recorded; KARE ULM never infers attendance.",
        "by_student": [by_student[k] for k in sorted(by_student)],
        "exam_sessions_excluded": True,
    }
