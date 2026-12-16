import uuid

from app.core.config import settings
from app.database.session import SessionLocal
from app.models.system import AuditLog
from app.models.user import User


def _create_user_via_api(client, headers, *, role="faculty", username=None, password="UserPass123!"):
    username = username or f"{role}_{uuid.uuid4().hex[:8]}"
    res = client.post(
        "/api/auth/users",
        headers=headers,
        json={
            "username": username,
            "full_name": f"Test {role.title()}",
            "password": password,
            "role": role,
        },
    )
    assert res.status_code == 200, res.text
    return res.json(), password


def _login(client, username, password):
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_login_accepts_json_and_form_and_rejects_bad_password(api_client, admin_credentials):
    username, password = admin_credentials

    json_res = api_client.post("/api/auth/login", json={"username": username, "password": password})
    assert json_res.status_code == 200
    body = json_res.json()
    assert body["role"] == "admin"
    assert body["token_type"] == "bearer"
    assert body["user"]["username"] == username

    form_res = api_client.post(
        "/api/auth/login",
        data={"username": username, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert form_res.status_code == 200
    assert form_res.json()["access_token"]

    bad = api_client.post("/api/auth/login", json={"username": username, "password": "wrong-password"})
    assert bad.status_code == 401

    with SessionLocal() as db:
        assert db.query(AuditLog).filter(AuditLog.action == "login_failed").count() >= 1


def test_me_requires_valid_bearer_token(api_client, admin_headers):
    assert api_client.get("/api/auth/me").status_code == 401
    assert api_client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.token"}).status_code == 401
    res = api_client.get("/api/auth/me", headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["role"] == "admin"


def test_user_management_and_role_restrictions(api_client, admin_headers):
    admin_only = api_client.get("/api/auth/users")
    assert admin_only.status_code == 401

    faculty, password = _create_user_via_api(api_client, admin_headers, role="faculty")
    faculty_token = _login(api_client, faculty["username"], password)
    faculty_headers = {"Authorization": f"Bearer {faculty_token}"}

    # Faculty can read academic data but cannot create users.
    assert api_client.get("/api/auth/users", headers=faculty_headers).status_code == 403
    forbidden_create = api_client.post(
        "/api/auth/users",
        headers=faculty_headers,
        json={
            "username": f"nope_{uuid.uuid4().hex[:6]}",
            "full_name": "Nope",
            "password": "Password123!",
            "role": "faculty",
        },
    )
    assert forbidden_create.status_code == 403

    # Admin can update and deactivate a user.
    updated = api_client.patch(
        f"/api/auth/users/{faculty['user_id']}",
        headers=admin_headers,
        json={"full_name": "Updated Faculty", "is_active": False},
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Updated Faculty"
    assert updated.json()["is_active"] is False

    # Deactivated user can no longer log in.
    res = api_client.post("/api/auth/login", json={"username": faculty["username"], "password": password})
    assert res.status_code == 401


def test_faculty_and_admin_can_approve_and_revoke_devices(api_client, admin_headers):
    faculty, password = _create_user_via_api(api_client, admin_headers, role="faculty")
    faculty_headers = {"Authorization": f"Bearer {_login(api_client, faculty['username'], password)}"}

    device_id = f"pc-rbac-{uuid.uuid4().hex[:10]}"
    enrolled = api_client.post(
        "/api/client/devices/enroll",
        json={"device_id": device_id, "device_name": "RBAC PC", "os_info": "Windows 11"},
    )
    assert enrolled.status_code == 200

    # Faculty lists devices, revokes, approves.
    listed = api_client.get("/api/admin/devices", headers=faculty_headers)
    assert listed.status_code == 200
    assert any(d["device_id"] == device_id for d in listed.json()["items"])

    revoked = api_client.post(f"/api/admin/devices/{device_id}/revoke", headers=faculty_headers)
    assert revoked.status_code == 200
    assert revoked.json()["status"] == "revoked"

    # Revoked device is rejected by heartbeat and status.
    assert api_client.post(f"/api/client/devices/{device_id}/heartbeat").status_code == 403
    assert api_client.get(f"/api/client/devices/{device_id}").json()["status"] == "revoked"
    assert api_client.get(f"/api/client/me/session?device_id={device_id}").status_code == 403

    approved = api_client.post(f"/api/admin/devices/{device_id}/approve", headers=admin_headers)
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert api_client.post(f"/api/client/devices/{device_id}/heartbeat").status_code == 200

    # Unknown device returns 404.
    assert api_client.post("/api/admin/devices/pc-does-not-exist/approve", headers=admin_headers).status_code == 404

    # Audit logs are admin-only and contain the approve/revoke actions.
    assert api_client.get("/api/admin/audit-logs", headers=faculty_headers).status_code == 403
    audit = api_client.get("/api/admin/audit-logs", headers=admin_headers)
    assert audit.status_code == 200
    actions = [item["action"] for item in audit.json()["items"]]
    assert "device_revoked" in actions
    assert "device_approved" in actions


def test_student_role_is_denied_admin_and_academic_routes(api_client, admin_headers):
    student, password = _create_user_via_api(api_client, admin_headers, role="student")
    headers = {"Authorization": f"Bearer {_login(api_client, student['username'], password)}"}
    assert api_client.get("/api/admin/devices", headers=headers).status_code == 403
    assert api_client.get("/api/academic/departments", headers=headers).status_code == 403
    assert api_client.get("/api/operations/computers", headers=headers).status_code == 403
    assert api_client.get("/api/reports/devices.xlsx", headers=headers).status_code == 403
    assert api_client.get("/api/backups", headers=headers).status_code == 403
    # Student user row is persisted with hashed password, never plaintext.
    with SessionLocal() as db:
        row = db.query(User).filter(User.username == student["username"]).first()
        assert row is not None
        assert row.password_hash != password
        assert row.password_hash.startswith("$argon2id$")
