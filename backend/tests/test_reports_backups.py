import io
import sqlite3
import uuid
from pathlib import Path

from openpyxl import load_workbook

from tests.helpers import new_tag, setup_students


def _create_faculty_headers(client, admin_headers):
    username = f"faculty_{uuid.uuid4().hex[:8]}"
    password = "FacultyPass123!"
    res = client.post(
        "/api/auth/users",
        headers=admin_headers,
        json={
            "username": username,
            "full_name": "Report Faculty",
            "password": password,
            "role": "faculty",
        },
    )
    assert res.status_code == 200, res.text
    login = client.post("/api/auth/login", json={"username": username, "password": password})
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _create_attendance_data(client, headers, tag):
    # Close any session left active by another test in the shared test database.
    for existing in client.get("/api/operations/sessions?status=active", headers=headers).json()["items"]:
        client.post(f"/api/operations/sessions/{existing['id']}/complete", headers=headers)
    _, _, students = setup_students(client, headers, tag, count=1)
    pc = client.post(
        "/api/operations/computers",
        headers=headers,
        json={"name": f"PC-REP-{tag}"},
    )
    assert pc.status_code == 201, pc.text
    session = client.post(
        "/api/operations/sessions",
        headers=headers,
        json={"title": f"Report Lab {tag}"},
    )
    assert session.status_code == 201, session.text
    session_id = session.json()["id"]
    assert client.post(f"/api/operations/sessions/{session_id}/start", headers=headers).status_code == 200
    assert (
        client.post(
            f"/api/operations/sessions/{session_id}/students",
            headers=headers,
            json={"student_id": students[0]["id"]},
        ).status_code
        == 201
    )
    alloc = client.post(
        f"/api/operations/sessions/{session_id}/allocate",
        headers=headers,
        json={"mode": "auto"},
    )
    assert alloc.status_code == 201, alloc.text
    att = client.post(
        "/api/operations/attendance",
        headers=headers,
        json={"session_id": session_id, "student_id": students[0]["id"], "status": "present"},
    )
    assert att.status_code == 201, att.text
    return session_id, students[0]


def test_reports_csv_pdf_and_xlsx(api_client, admin_headers):
    tag = new_tag()
    session_id, student = _create_attendance_data(api_client, admin_headers, tag)

    # Unauthenticated requests are rejected.
    assert api_client.get("/api/reports/attendance.csv").status_code == 401

    csv_res = api_client.get(f"/api/reports/attendance.csv?session_id={session_id}", headers=admin_headers)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    text = csv_res.content.decode("utf-8")
    assert text.startswith("attendance_id,session_id,session_title")
    assert student["register_no"] in text
    assert "present" in text

    pdf_res = api_client.get(f"/api/reports/attendance.pdf?session_id={session_id}", headers=admin_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")
    assert len(pdf_res.content) > 1000

    xlsx_res = api_client.get("/api/reports/devices.xlsx", headers=admin_headers)
    assert xlsx_res.status_code == 200
    assert xlsx_res.content.startswith(b"PK")
    wb = load_workbook(io.BytesIO(xlsx_res.content))
    assert wb.sheetnames == ["Devices", "Computers"]
    device_headers = [cell.value for cell in wb["Devices"][1]]
    assert device_headers[0] == "device_id"
    computer_headers = [cell.value for cell in wb["Computers"][1]]
    assert "name" in computer_headers

    # Faculty can generate reports too.
    faculty_headers = _create_faculty_headers(api_client, admin_headers)
    assert api_client.get("/api/reports/attendance.csv", headers=faculty_headers).status_code == 200


def test_backups_create_list_download_and_stage_restore(api_client, admin_headers):
    faculty_headers = _create_faculty_headers(api_client, admin_headers)

    # Backups are admin-only.
    assert api_client.get("/api/backups", headers=faculty_headers).status_code == 403
    assert api_client.post("/api/backups", headers=faculty_headers).status_code == 403

    created = api_client.post("/api/backups", headers=admin_headers)
    assert created.status_code == 201, created.text
    backup = created.json()
    assert backup["status"] == "created"
    assert backup["size_bytes"] > 0
    assert Path(backup["path"]).exists()

    listed = api_client.get("/api/backups", headers=admin_headers)
    assert listed.status_code == 200
    assert any(item["id"] == backup["id"] for item in listed.json()["items"])

    downloaded = api_client.get(f"/api/backups/{backup['id']}/download", headers=admin_headers)
    assert downloaded.status_code == 200
    assert downloaded.content.startswith(b"SQLite format 3")
    # Downloaded snapshot is a valid SQLite database.
    check_path = Path(backup["path"]).with_suffix(".download-check.db")
    check_path.write_bytes(downloaded.content)
    try:
        conn = sqlite3.connect(str(check_path))
        try:
            assert conn.execute("PRAGMA integrity_check;").fetchone()[0].lower() == "ok"
        finally:
            conn.close()
    finally:
        check_path.unlink(missing_ok=True)

    restored = api_client.post(f"/api/backups/{backup['id']}/restore", headers=admin_headers)
    assert restored.status_code == 200, restored.text
    restore_body = restored.json()
    assert restore_body["status"] == "restore_pending"
    pending = Path(restore_body["restore_path"])
    assert pending.name.endswith(".restore-pending")
    assert pending.exists()
    assert pending.read_bytes().startswith(b"SQLite format 3")

    # Missing backup returns 404.
    assert api_client.get("/api/backups/999999/download", headers=admin_headers).status_code == 404
    assert api_client.post("/api/backups/999999/restore", headers=admin_headers).status_code == 404
