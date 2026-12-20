"""Admin sheets (one-click upload), single-admin mode, and strict IST."""

import io
import uuid
from datetime import datetime, timezone

import pytest
from openpyxl import Workbook, load_workbook

from app.core.config import settings
from app.core.time import IST, format_ist_iso, to_ist
from app.database.session import SessionLocal
from app.models.user import Role, User
from app.services import auth_service


def _admin_count() -> int:
    with SessionLocal() as db:
        role = db.query(Role).filter(Role.name == "admin").first()
        return int(db.query(User).filter(User.role_id == role.id).count()) if role else 0


def _setup_academic(client, headers):
    tag = uuid.uuid4().hex[:5].upper()
    code = f"SH{tag}"
    dept = client.post("/api/academic/departments", headers=headers, json={"code": code, "name": f"Sheet Dept {tag}"})
    assert dept.status_code == 201, dept.text
    year = client.post(
        "/api/academic/academic-years",
        headers=headers,
        json={"name": f"2099-{tag}", "start_year": 2099, "end_year": 2100},
    )
    assert year.status_code == 201, year.text
    semester = client.post(
        "/api/academic/semesters",
        headers=headers,
        json={"academic_year_id": year.json()["id"], "name": f"Sheet Semester {tag}", "semester_number": 1},
    )
    assert semester.status_code == 201, semester.text
    section = client.post(
        "/api/academic/class-sections",
        headers=headers,
        json={"department_id": dept.json()["id"], "semester_id": semester.json()["id"], "name": "A", "year_number": 1},
    )
    assert section.status_code == 201, section.text
    return code


def _workbook_bytes(faculty_rows, student_rows) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Faculty"
    ws.append(["username", "full_name", "role", "active", "temporary_password"])
    for row in faculty_rows:
        ws.append(row)
    ws2 = wb.create_sheet("Students")
    ws2.append(["register_no", "full_name", "email", "department_code", "year_number", "semester_number", "section"])
    for row in student_rows:
        ws2.append(row)
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def test_ist_formatting_is_strictly_asia_kolkata():
    dt = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
    assert format_ist_iso(dt) == "2026-01-01T05:30:00+05:30"
    assert to_ist(dt).utcoffset().total_seconds() == 5.5 * 3600
    assert to_ist(dt).tzinfo == IST


def test_single_admin_mode_blocks_second_admin(api_client, admin_headers, monkeypatch):
    monkeypatch.setattr(settings, "single_admin_mode", True)
    res = api_client.post(
        "/api/v1/auth/users",
        headers=admin_headers,
        json={
            "username": f"secondadmin_{uuid.uuid4().hex[:6]}",
            "full_name": "Second Admin",
            "password": "AnotherPass123!",
            "role": "admin",
        },
    )
    assert res.status_code == 403, res.text
    assert "Only one administrator" in res.text


def test_sheet_templates_download_and_faculty_forbidden(api_client, admin_headers):
    res = api_client.get("/api/v1/admin/sheets/template.xlsx", headers=admin_headers)
    assert res.status_code == 200, res.text
    wb = load_workbook(io.BytesIO(res.content), read_only=True)
    assert wb.sheetnames == ["Instructions", "Faculty", "Students", "Computers"]
    faculty_headers = [c.value for c in next(wb["Faculty"].iter_rows(min_row=1, max_row=1))]
    assert faculty_headers == ["username", "full_name", "role", "active", "temporary_password"]
    wb.close()

    assert api_client.get("/api/v1/admin/sheets/template.xlsx").status_code == 401

    # A faculty user cannot download sheets or upload.
    faculty_name = f"sheetfac_{uuid.uuid4().hex[:6]}"
    created = api_client.post(
        "/api/v1/auth/users",
        headers=admin_headers,
        json={"username": faculty_name, "full_name": "Sheet Faculty", "password": "FacultyPass123!", "role": "faculty"},
    )
    assert created.status_code == 200, created.text
    login = api_client.post("/api/v1/auth/login", json={"username": faculty_name, "password": "FacultyPass123!"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert api_client.get("/api/v1/admin/sheets/template.xlsx", headers=headers).status_code == 403
    upload = api_client.post(
        "/api/v1/admin/sheets/upload",
        headers=headers,
        files={"file": ("sheet.xlsx", io.BytesIO(b"x"), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert upload.status_code == 403


def test_sheet_upload_creates_updates_and_deactivates(api_client, admin_headers, admin_credentials):
    code = _setup_academic(api_client, admin_headers)
    admin_username, _ = admin_credentials

    # Existing faculty who will be missing from the latest sheet.
    old_name = f"oldfac_{uuid.uuid4().hex[:6]}"
    old = api_client.post(
        "/api/v1/auth/users",
        headers=admin_headers,
        json={"username": old_name, "full_name": "Old Faculty", "password": "FacultyPass123!", "role": "faculty"},
    )
    assert old.status_code == 200, old.text

    suffix = uuid.uuid4().hex[:6]
    reg1, reg2 = f"SHT{suffix}A", f"SHT{suffix}B"
    content = _workbook_bytes(
        [
            [f"newfac_{suffix}", "New Faculty", "faculty", "yes", ""],
            [admin_username, "Administrator Renamed In Sheet", "faculty", "no", ""],  # admin protected
            ["badadmin", "Bad Admin", "admin", "yes", ""],
        ],
        [
            [reg1, "Student One", "one@example.com", code, 1, 1, "A"],
            [reg2, "Student Two", "two@example.com", code, 1, 1, "A"],
        ],
    )
    res = api_client.post(
        "/api/v1/admin/sheets/upload",
        headers=admin_headers,
        files={"file": ("sheet.xlsx", io.BytesIO(content), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"deactivate_missing": "true"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["faculty"]["created"] == 1
    assert len(body["faculty"]["new_passwords"]) == 1
    assert body["faculty"]["new_passwords"][0]["password"]
    assert any("administrator account cannot" in e["error"] for e in body["faculty"]["errors"])
    assert body["students"]["created"] == 2

    # Generated temporary password works; missing old faculty is deactivated.
    temp = body["faculty"]["new_passwords"][0]
    assert api_client.post("/api/v1/auth/login", json={"username": temp["username"], "password": temp["password"]}).status_code == 200
    assert api_client.post("/api/v1/auth/login", json={"username": old_name, "password": "FacultyPass123!"}).status_code == 401

    # Administrator unchanged by the sheet (still admin, still active).
    with SessionLocal() as db:
        admin = db.query(User).filter(User.username == admin_username).first()
        assert admin is not None and admin.is_active
        assert auth_service.get_role_name(db, admin.role_id) == "admin"

    # Second (latest) sheet updates names and deactivates the missing student.
    content2 = _workbook_bytes(
        [[temp["username"], "Renamed Faculty", "faculty", "yes", ""]],
        [[reg1, "Student One Renamed", "one@example.com", code, 1, 1, "A"]],
    )
    res2 = api_client.post(
        "/api/v1/admin/sheets/upload",
        headers=admin_headers,
        files={"file": ("sheet2.xlsx", io.BytesIO(content2), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"deactivate_missing": "true"},
    )
    assert res2.status_code == 200, res2.text
    body2 = res2.json()
    assert body2["faculty"]["updated"] == 1
    assert body2["students"]["updated"] == 1
    assert body2["students"]["deactivated"] >= 1

    with SessionLocal() as db:
        renamed = db.query(User).filter(User.username == temp["username"]).first()
        assert renamed is not None and renamed.full_name == "Renamed Faculty"
        students = api_client.get("/api/students", headers=admin_headers).json()["items"]
        by_reg = {s["register_no"]: s for s in students}
        assert by_reg[reg1]["full_name"] == "Student One Renamed"
        assert by_reg[reg2]["is_active"] is False


def test_admin_restart_endpoint_requires_admin_and_is_safe_without_supervisor(api_client, admin_headers):
    res = api_client.post("/api/v1/admin/restart", headers=admin_headers)
    assert res.status_code == 200, res.text
    # TestClient has no supervisor server attached: must not kill the process.
    assert res.json()["restart_scheduled"] is False
    assert api_client.post("/api/v1/admin/restart").status_code == 401


def test_last_admin_cannot_be_demoted_or_deactivated(api_client, admin_headers):
    if _admin_count() != 1:
        pytest.skip("Shared test database already has multiple admins; last-admin rule needs a fresh DB")
    with SessionLocal() as db:
        admin_role = db.query(Role).filter(Role.name == "admin").first()
        sole = db.query(User).filter(User.role_id == admin_role.id).first()
        sole_id = sole.user_id
    demote = api_client.patch(f"/api/v1/auth/users/{sole_id}", headers=admin_headers, json={"role": "faculty"})
    assert demote.status_code == 403, demote.text
    deactivate = api_client.patch(f"/api/v1/auth/users/{sole_id}", headers=admin_headers, json={"is_active": False})
    assert deactivate.status_code == 403, deactivate.text
