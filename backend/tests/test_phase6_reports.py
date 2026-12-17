"""Phase 6: timetable generation/import, analytics, expanded reports."""

import io
import uuid
from datetime import datetime, timezone

from openpyxl import load_workbook

from app.database.session import SessionLocal
from app.models.academic import Student
from app.models.operations import AttendanceEvent, PracticalSession, SessionStudent
from app.security.auth import as_utc


def _setup_academic(client, headers):
    tag = uuid.uuid4().hex[:5].upper()
    dept = client.post(
        "/api/academic/departments",
        headers=headers,
        json={"code": f"P6{tag}", "name": f"Phase6 Dept {tag}"},
    )
    assert dept.status_code == 201, dept.text
    year = client.post(
        "/api/academic/academic-years",
        headers=headers,
        json={"name": f"2098-{tag}", "start_year": 2098, "end_year": 2099},
    )
    assert year.status_code == 201, year.text
    semester = client.post(
        "/api/academic/semesters",
        headers=headers,
        json={"academic_year_id": year.json()["id"], "name": f"P6 Sem {tag}", "semester_number": 3},
    )
    assert semester.status_code == 201, semester.text
    section = client.post(
        "/api/academic/class-sections",
        headers=headers,
        json={
            "department_id": dept.json()["id"],
            "semester_id": semester.json()["id"],
            "name": "A",
            "year_number": 2,
        },
    )
    assert section.status_code == 201, section.text
    subject = client.post(
        "/api/academic/subjects",
        headers=headers,
        json={"code": f"CS{tag}", "name": "Phase6 Subject", "department_id": dept.json()["id"]},
    )
    assert subject.status_code == 201, subject.text
    practical = client.post(
        "/api/academic/practicals",
        headers=headers,
        json={
            "subject_id": subject.json()["id"],
            "code": f"P6{tag}",
            "title": "Phase6 Practical",
            "description": "Lab",
        },
    )
    assert practical.status_code == 201, practical.text
    faculty = client.post(
        "/api/auth/users",
        headers=headers,
        json={
            "username": f"p6fac_{tag.lower()}",
            "full_name": "Phase6 Faculty",
            "password": "FacultyPass123!",
            "role": "faculty",
        },
    )
    assert faculty.status_code == 200, faculty.text
    return {
        "tag": tag,
        "dept_code": dept.json()["code"],
        "section_id": section.json()["id"],
        "subject_id": subject.json()["id"],
        "subject_code": subject.json()["code"],
        "practical_id": practical.json()["id"],
        "practical_code": practical.json()["code"],
        "faculty_id": faculty.json()["id"],
        "faculty_username": faculty.json()["username"],
    }


def _add_timetable(client, headers, ctx, day=0, start="09:00", end="11:00"):
    res = client.post(
        "/api/academic/timetable",
        headers=headers,
        json={
            "class_section_id": ctx["section_id"],
            "subject_id": ctx["subject_id"],
            "practical_id": ctx["practical_id"],
            "faculty_user_id": ctx["faculty_id"],
            "day_of_week": day,
            "start_time": start,
            "end_time": end,
            "lab_id": "lab-01",
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_generate_sessions_from_timetable_is_idempotent_and_ist(api_client, admin_headers):
    ctx = _setup_academic(api_client, admin_headers)
    _add_timetable(api_client, admin_headers, ctx, day=0)  # Mondays 09:00-11:00 IST

    payload = {"date_from": "2026-12-21", "date_to": "2026-12-28", "lab_id": "lab-01"}
    first = api_client.post("/api/operations/sessions/generate", headers=admin_headers, json=payload)
    assert first.status_code == 200, first.text
    # Other tests in the shared suite DB may also have Monday timetable
    # entries, so assert on our own generated sessions by id.
    assert first.json()["created"] >= 2  # Mon 21 Dec and Mon 28 Dec 2026
    assert first.json()["errors"] == []
    with SessionLocal() as db:
        ours = [
            s
            for s in db.query(PracticalSession)
            .filter(PracticalSession.id.in_(first.json()["session_ids"]))
            .all()
            if s.practical_id == ctx["practical_id"]
        ]
        assert len(ours) == 2
        for session in ours:
            start = as_utc(session.starts_at)
            assert (start.hour, start.minute) == (3, 30)  # 09:00 IST in UTC
            assert session.status == "scheduled"

    second = api_client.post("/api/operations/sessions/generate", headers=admin_headers, json=payload)
    assert second.status_code == 200
    assert second.json()["created"] == 0
    assert second.json()["skipped"] >= 2


def test_generate_sessions_validates_range(api_client, admin_headers):
    res = api_client.post(
        "/api/operations/sessions/generate",
        headers=admin_headers,
        json={"date_from": "2026-12-28", "date_to": "2026-12-21"},
    )
    assert res.status_code == 400


def test_timetable_import_create_update_and_errors(api_client, admin_headers):
    ctx = _setup_academic(api_client, admin_headers)
    header = "day_of_week,start_time,end_time,department_code,year_number,semester_number,section,subject_code,practical_code,faculty_username,lab_id"
    good = f"2,14:00,16:00,{ctx['dept_code']},2,3,A,{ctx['subject_code']},{ctx['practical_code']},{ctx['faculty_username']},lab-01"
    bad = "2,14:00,16:00,NOPEXX,2,3,A," + ctx["subject_code"] + ",,,lab-01"
    content = f"{header}\n{good}\n{bad}\n".encode()

    first = api_client.post(
        "/api/academic/timetable/import",
        headers=admin_headers,
        files={"file": ("timetable.csv", io.BytesIO(content), "text/csv")},
    )
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["created"] == 1
    assert len(body["errors"]) == 1

    second = api_client.post(
        "/api/academic/timetable/import",
        headers=admin_headers,
        files={"file": ("timetable.csv", io.BytesIO(content), "text/csv")},
    )
    assert second.status_code == 200
    assert second.json()["created"] == 0
    assert second.json()["updated"] == 1


def _seed_attendance(ctx, register_a, register_b):
    with SessionLocal() as db:
        dept_id = db.query(Student).filter(Student.register_no == register_a).first()
        # Students may already exist from other tests; create fresh ones.
        from app.models.academic import Department

        dept = db.query(Department).filter(Department.code == ctx["dept_code"]).first()
        s1 = Student(register_no=register_a, full_name="Analytics A", department_id=dept.id, is_active=True)
        s2 = Student(register_no=register_b, full_name="Analytics B", department_id=dept.id, is_active=True)
        if db.query(Student).filter(Student.register_no == register_a).first() is None:
            db.add(s1)
        if db.query(Student).filter(Student.register_no == register_b).first() is None:
            db.add(s2)
        db.flush()
        s1 = db.query(Student).filter(Student.register_no == register_a).first()
        s2 = db.query(Student).filter(Student.register_no == register_b).first()
        session = PracticalSession(
            lab_id="lab-01",
            title=f"Analytics Session {ctx['tag']}",
            status="completed",
            exam_mode=False,
            starts_at=datetime(2026, 12, 21, 3, 30, tzinfo=timezone.utc),  # 09:00 IST
            ends_at=datetime(2026, 12, 21, 5, 30, tzinfo=timezone.utc),
        )
        db.add(session)
        db.flush()
        db.add(SessionStudent(session_id=session.id, student_id=s1.id, status="enrolled"))
        db.add(SessionStudent(session_id=session.id, student_id=s2.id, status="enrolled"))
        db.add(
            AttendanceEvent(
                session_id=session.id,
                student_id=s1.id,
                status="present",
                source="manual",
                marked_at=datetime(2026, 12, 21, 3, 35, tzinfo=timezone.utc),
            )
        )
        db.commit()
        return session.id


def test_attendance_analytics_actual_vs_missing(api_client, admin_headers):
    ctx = _setup_academic(api_client, admin_headers)
    tag = ctx["tag"]
    reg_a, reg_b = f"P6A{tag}", f"P6B{tag}"
    session_id = _seed_attendance(ctx, reg_a, reg_b)

    res = api_client.get(
        "/api/reports/analytics/attendance",
        headers=admin_headers,
        params={"date_from": "2026-12-21", "date_to": "2026-12-21", "session_id": session_id},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["expected_student_sessions"] == 2
    assert body["actual_present"] == 1
    assert body["actual_absent"] == 0
    assert body["unmarked_missing"] == 1
    assert body["inferred"] == 0
    by_reg = {r["register_no"]: r for r in body["by_student"]}
    assert by_reg[reg_a]["present"] == 1 and by_reg[reg_a]["attendance_percent"] == 100.0
    assert by_reg[reg_b]["unmarked_missing"] == 1 and by_reg[reg_b]["attendance_percent"] == 0.0

    # Date filter excludes the session on other days.
    outside = api_client.get(
        "/api/reports/analytics/attendance",
        headers=admin_headers,
        params={"date_from": "2026-12-22", "date_to": "2026-12-22"},
    )
    assert outside.json()["expected_student_sessions"] == 0


def test_expanded_reports_student_pdf_and_xlsx(api_client, admin_headers):
    ctx = _setup_academic(api_client, admin_headers)
    tag = ctx["tag"]
    reg_a, reg_b = f"P6C{tag}", f"P6D{tag}"
    _seed_attendance(ctx, reg_a, reg_b)

    csv_res = api_client.get(
        "/api/reports/attendance.csv",
        headers=admin_headers,
        params={"register_no": reg_a},
    )
    assert csv_res.status_code == 200
    assert reg_a in csv_res.text and reg_b not in csv_res.text
    assert "+05:30" in csv_res.text or "05:30" in csv_res.text  # IST marked_at

    pdf_res = api_client.get(
        "/api/reports/student.pdf",
        headers=admin_headers,
        params={"register_no": reg_a},
    )
    assert pdf_res.status_code == 200 and pdf_res.content.startswith(b"%PDF")

    missing = api_client.get(
        "/api/reports/student.pdf",
        headers=admin_headers,
        params={"register_no": f"NOPE{tag}"},
    )
    assert missing.status_code == 404

    students = api_client.get("/api/reports/students.xlsx", headers=admin_headers)
    assert students.status_code == 200
    wb = load_workbook(io.BytesIO(students.content), read_only=True)
    assert "Students" in wb.sheetnames and "Enrollments" in wb.sheetnames
    wb.close()

    att_xlsx = api_client.get(
        "/api/reports/attendance.xlsx",
        headers=admin_headers,
        params={"register_no": reg_a},
    )
    assert att_xlsx.status_code == 200
    wb = load_workbook(io.BytesIO(att_xlsx.content), read_only=True)
    assert "Attendance" in wb.sheetnames
    wb.close()
