"""Student registration-number login, forced change, single session, token attendance."""

import uuid
from datetime import datetime, timezone

from app.database.session import SessionLocal
from app.models.academic import Department, Student
from app.models.device import StudentDevice
from app.models.operations import Allocation, Computer, PracticalSession, SessionStudent
from app.models.user import User


def _setup_student_and_device(tag: str):
    register_no = f"STU{tag}"
    device_id = f"device-{tag}-approved-1"
    with SessionLocal() as db:
        dept = db.query(Department).filter(Department.code == f"SA{tag}").first()
        if dept is None:
            dept = Department(code=f"SA{tag}", name=f"Student Auth {tag}")
            db.add(dept)
            db.flush()
        student = Student(
            register_no=register_no,
            full_name="Auth Student",
            email=None,
            department_id=dept.id,
            is_active=True,
        )
        db.add(student)
        db.add(
            StudentDevice(
                device_id=device_id,
                device_name=f"PC {tag}",
                os_info="Windows 11",
                app_version="0.1.0",
                lab_id="lab-01",
                status="approved",
                enrolled_at=datetime.now(timezone.utc),
            )
        )
        db.commit()
    return register_no, device_id


def test_student_login_first_password_forces_change_and_single_session(api_client):
    tag = uuid.uuid4().hex[:6].upper()
    register_no, device_id = _setup_student_and_device(tag)

    # Unapproved/unknown device is rejected before any student check.
    bad_device = api_client.post(
        "/api/v1/student-auth/login",
        json={"register_no": register_no, "password": register_no, "device_id": "device-not-approved-1"},
    )
    assert bad_device.status_code == 403, bad_device.text

    wrong = api_client.post(
        "/api/v1/student-auth/login",
        json={"register_no": register_no, "password": "wrong-password", "device_id": device_id},
    )
    assert wrong.status_code == 401

    first = api_client.post(
        "/api/v1/student-auth/login",
        json={"register_no": register_no, "password": register_no, "device_id": device_id},
    )
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["register_no"] == register_no
    assert body["must_change_password"] is True
    assert body["previous_session_revoked"] is False
    first_token = body["access_token"]

    with SessionLocal() as db:
        linked = db.query(User).filter(User.username == register_no).first()
        assert linked is not None
        assert linked.must_change_password is True

    me = api_client.get(
        "/api/v1/student-auth/me",
        headers={"Authorization": f"Bearer {first_token}"},
    )
    assert me.status_code == 200 and me.json()["must_change_password"] is True

    # Short passwords are rejected (schema / service validation).
    short = api_client.post(
        "/api/v1/student-auth/change-password",
        headers={"Authorization": f"Bearer {first_token}"},
        json={"current_password": register_no, "new_password": "short"},
    )
    assert short.status_code in {400, 422}

    changed = api_client.post(
        "/api/v1/student-auth/change-password",
        headers={"Authorization": f"Bearer {first_token}"},
        json={"current_password": register_no, "new_password": "BrandNewPass123!"},
    )
    assert changed.status_code == 200, changed.text
    changed_token = changed.json()["access_token"]
    working_password = "BrandNewPass123!"

    me2 = api_client.get(
        "/api/v1/student-auth/me",
        headers={"Authorization": f"Bearer {changed_token}"},
    )
    assert me2.json()["must_change_password"] is False

    # The token from before the change was revoked.
    assert api_client.get("/api/v1/student-auth/me", headers={"Authorization": f"Bearer {first_token}"}).status_code == 401

    # Old initial password no longer works; new password does.
    assert api_client.post(
        "/api/v1/student-auth/login",
        json={"register_no": register_no, "password": register_no, "device_id": device_id},
    ).status_code == 401

    # Second sign-in kicks the previous session (single active session).
    second_device = f"device-{tag}-approved-2"
    with SessionLocal() as db:
        db.add(
            StudentDevice(
                device_id=second_device,
                device_name=f"PC2 {tag}",
                os_info="Windows 11",
                app_version="0.1.0",
                lab_id="lab-01",
                status="approved",
                enrolled_at=datetime.now(timezone.utc),
            )
        )
        db.commit()
    probe = api_client.post(
        "/api/v1/student-auth/login",
        json={"register_no": register_no, "password": working_password, "device_id": device_id},
    )
    assert probe.status_code == 200, probe.text
    kicked_token = probe.json()["access_token"]

    second = api_client.post(
        "/api/v1/student-auth/login",
        json={"register_no": register_no, "password": working_password, "device_id": second_device},
    )
    assert second.status_code == 200, second.text
    assert second.json()["previous_session_revoked"] is True
    assert api_client.get("/api/v1/student-auth/me", headers={"Authorization": f"Bearer {kicked_token}"}).status_code == 401


def test_student_token_attendance_resolves_correct_student(api_client):
    tag = uuid.uuid4().hex[:6].upper()
    register_no, device_id = _setup_student_and_device(tag)

    with SessionLocal() as db:
        student = db.query(Student).filter(Student.register_no == register_no).first()
        computer = Computer(lab_id="lab-01", name=f"AuthPC-{tag}", status="available", is_active=True)
        db.add(computer)
        db.flush()
        session = PracticalSession(
            lab_id="lab-01",
            title=f"Auth Session {tag}",
            status="active",
            exam_mode=False,
        )
        db.add(session)
        db.flush()
        db.add(
            Allocation(
                session_id=session.id,
                student_id=student.id,
                computer_id=computer.id,
                status="active",
            )
        )
        db.add(SessionStudent(session_id=session.id, student_id=student.id, status="enrolled"))
        db.commit()
        session_id = session.id

    login = api_client.post(
        "/api/v1/student-auth/login",
        json={"register_no": register_no, "password": register_no, "device_id": device_id},
    )
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    marked = api_client.post(
        "/api/client/attendance",
        headers=headers,
        json={"device_id": device_id, "session_id": session_id, "status": "present"},
    )
    assert marked.status_code == 200, marked.text
