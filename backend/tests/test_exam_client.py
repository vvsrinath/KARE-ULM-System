"""Student-client Examination Mode: current exam, seat, token attendance."""

import uuid
from datetime import datetime, timezone

from app.database.session import SessionLocal
from app.models.academic import Department, Student
from app.models.device import StudentDevice
from app.models.operations import Computer, ExamAllocation, ExamRoster, ExamSession


def _setup(tag: str):
    register_no = f"EXA{tag}"
    other_no = f"EXB{tag}"
    device_id = f"exam-device-{tag}-1"
    with SessionLocal() as db:
        dept = db.query(Department).filter(Department.code == f"EX{tag}").first()
        if dept is None:
            dept = Department(code=f"EX{tag}", name=f"Exam Dept {tag}")
            db.add(dept)
            db.flush()
        student = Student(register_no=register_no, full_name="Exam Student", department_id=dept.id, is_active=True)
        other = Student(register_no=other_no, full_name="Other Student", department_id=dept.id, is_active=True)
        db.add_all([student, other])
        db.add(StudentDevice(device_id=device_id, device_name=f"Exam PC {tag}", os_info="Windows 11",
                             app_version="0.1.0", lab_id="lab-01", status="approved",
                             enrolled_at=datetime.now(timezone.utc)))
        db.flush()
        computer = Computer(lab_id="lab-01", name=f"EXAMPC-{tag}", status="available", is_active=True)
        db.add(computer)
        db.flush()
        exam = ExamSession(lab_id="lab-01", title=f"Midterm {tag}", course_code=f"MID{tag}",
                           status="active", starts_at=datetime.now(timezone.utc))
        db.add(exam)
        db.flush()
        db.add(ExamRoster(exam_session_id=exam.id, student_id=student.id, seat_label="A-07"))
        db.add(ExamAllocation(exam_session_id=exam.id, student_id=student.id, computer_id=computer.id, status="active"))
        db.commit()
        return register_no, other_no, device_id, exam.id


def _student_token(client, register_no, device_id):
    login = client.post("/api/v1/student-auth/login", json={
        "register_no": register_no, "password": register_no, "device_id": device_id,
    })
    assert login.status_code == 200, login.text
    return login.json()["access_token"]


def test_student_sees_current_exam_and_marks_attendance(api_client):
    tag = uuid.uuid4().hex[:5].upper()
    register_no, _other, device_id, exam_id = _setup(tag)
    token = _student_token(api_client, register_no, device_id)
    headers = {"Authorization": f"Bearer {token}"}

    current = api_client.get("/api/client/me/exam", headers=headers, params={"device_id": device_id})
    assert current.status_code == 200, current.text
    body = current.json()
    assert body["exam"]["id"] == exam_id
    assert body["exam"]["title"] == f"Midterm {tag}"
    assert body["allocation"]["seat_label"] == "A-07"
    assert body["attendance"] is None

    marked = api_client.post(
        "/api/client/exams/attendance",
        headers=headers,
        json={"device_id": device_id, "exam_session_id": exam_id, "status": "present"},
    )
    assert marked.status_code == 200, marked.text
    assert marked.json()["status"] == "present"

    again = api_client.get("/api/client/me/exam", headers=headers, params={"device_id": device_id})
    assert again.json()["attendance"]["status"] == "present"


def test_exam_fallback_and_wrong_student_rejected(api_client):
    tag = uuid.uuid4().hex[:5].upper()
    register_no, other_no, device_id, exam_id = _setup(tag)

    # No token: single active allocation resolves unambiguously.
    current = api_client.get("/api/client/me/exam", params={"device_id": device_id})
    assert current.status_code == 200, current.text
    assert current.json()["allocation"]["seat_label"] == "A-07"

    marked = api_client.post(
        "/api/client/exams/attendance",
        json={"device_id": device_id, "exam_session_id": exam_id, "status": "present"},
    )
    assert marked.status_code == 200, marked.text

    # A signed-in student with no exam allocation/roster is rejected.
    other_token = _student_token(api_client, other_no, device_id)
    rejected = api_client.post(
        "/api/client/exams/attendance",
        headers={"Authorization": f"Bearer {other_token}"},
        json={"device_id": device_id, "exam_session_id": exam_id, "status": "present"},
    )
    assert rejected.status_code in {400, 409}
