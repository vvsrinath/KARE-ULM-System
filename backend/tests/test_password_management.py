"""Own-password change + admin password reset."""

import uuid


def _make_faculty(client, headers):
    username = f"pwfac_{uuid.uuid4().hex[:8]}"
    res = client.post(
        "/api/v1/auth/users",
        headers=headers,
        json={"username": username, "full_name": "Password Faculty", "password": "FacultyPass123!", "role": "faculty"},
    )
    assert res.status_code == 200, res.text
    return res.json(), username


def test_change_own_password_rotates_session(api_client, admin_headers):
    faculty, username = _make_faculty(api_client, admin_headers)
    login = api_client.post("/api/v1/auth/login", json={"username": username, "password": "FacultyPass123!"})
    assert login.status_code == 200, login.text
    old_token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {old_token}"}

    wrong = api_client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "not-the-password", "new_password": "BrandNewPass123!"},
    )
    assert wrong.status_code == 401

    changed = api_client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "FacultyPass123!", "new_password": "BrandNewPass123!"},
    )
    assert changed.status_code == 200, changed.text
    new_token = changed.json()["access_token"]
    assert new_token != old_token

    # Old token revoked, new token works, old password no longer logs in.
    assert api_client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_token}"}).status_code == 200
    assert api_client.post("/api/v1/auth/login", json={"username": username, "password": "FacultyPass123!"}).status_code == 401
    assert api_client.post("/api/v1/auth/login", json={"username": username, "password": "BrandNewPass123!"}).status_code == 200


def test_admin_resets_faculty_password(api_client, admin_headers):
    faculty, username = _make_faculty(api_client, admin_headers)
    reset = api_client.patch(
        f"/api/v1/auth/users/{faculty['user_id']}",
        headers=admin_headers,
        json={"password": "ResetByAdmin123!"},
    )
    assert reset.status_code == 200, reset.text
    assert api_client.post("/api/v1/auth/login", json={"username": username, "password": "FacultyPass123!"}).status_code == 401
    assert api_client.post("/api/v1/auth/login", json={"username": username, "password": "ResetByAdmin123!"}).status_code == 200


def test_change_password_requires_authentication(api_client):
    res = api_client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "x", "new_password": "BrandNewPass123!"},
    )
    assert res.status_code == 401
