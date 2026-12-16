import base64
import hashlib
import uuid

from app.core.config import settings
from app.database.session import SessionLocal
from app.models.foundation import AuthSession, LoginAttempt
from app.models.system import AuditLog
from app.models.user import Role, User
from app.security.auth import (
    hash_password,
    password_needs_rehash,
    token_hash,
    verify_password,
)


def _legacy_pbkdf2_hash(password: str, salt: bytes = b"fixed-legacy-salt") -> str:
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    b64 = lambda raw: base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")  # noqa: E731
    return f"pbkdf2_sha256$200000${b64(salt)}${b64(digest)}"


def _create_user(client, admin_headers, role="faculty"):
    username = f"phase1_{role}_{uuid.uuid4().hex[:8]}"
    password = "Phase1Pass123!"
    res = client.post(
        "/api/v1/auth/users",
        headers=admin_headers,
        json={
            "username": username,
            "full_name": f"Phase 1 {role.title()}",
            "password": password,
            "role": role,
        },
    )
    assert res.status_code == 200, res.text
    return res.json(), password


def test_argon2id_hashing_and_legacy_pbkdf2_verification():
    hashed = hash_password("StrongPass123!")
    assert hashed.startswith("$argon2id$")
    assert verify_password("StrongPass123!", hashed)
    assert not verify_password("wrong-password", hashed)
    assert not password_needs_rehash(hashed)

    legacy = _legacy_pbkdf2_hash("LegacyPass123!")
    assert legacy.startswith("pbkdf2_sha256$")
    assert verify_password("LegacyPass123!", legacy)
    assert not verify_password("bad", legacy)
    assert password_needs_rehash(legacy)


def test_legacy_password_is_rehashed_to_argon2id_on_login(api_client):
    username = f"legacy_{uuid.uuid4().hex[:8]}"
    password = "LegacyPass123!"
    with SessionLocal() as db:
        role = db.query(Role).filter(Role.name == "faculty").first()
        if role is None:
            from app.services import auth_service

            auth_service.ensure_roles(db)
            role = db.query(Role).filter(Role.name == "faculty").first()
        user = User(
            user_id=f"usr_{uuid.uuid4().hex[:16]}",
            username=username,
            full_name="Legacy User",
            password_hash=_legacy_pbkdf2_hash(password),
            role_id=role.id,
            is_active=True,
        )
        db.add(user)
        db.commit()

    login = api_client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert login.status_code == 200, login.text
    with SessionLocal() as db:
        row = db.query(User).filter(User.username == username).first()
        assert row is not None
        assert row.password_hash.startswith("$argon2id$")


def test_v1_health_and_installation_are_real_and_authenticated(api_client, admin_headers):
    health = api_client.get("/api/v1/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["api_version"] == "v1"
    assert body["short_name"] == "KARE ULM"
    assert body["database"]["connected"] is True
    assert body["installation_id"].startswith("inst_")

    assert api_client.get("/api/v1/installation").status_code == 401
    one = api_client.get("/api/v1/installation", headers=admin_headers)
    assert one.status_code == 200, one.text
    data = one.json()
    assert data["installation_id"] == body["installation_id"]
    assert data["lab_id"]
    assert data["schema_version"] == "0006_semester_lifecycle"
    assert data["settings"]["timezone"] == "Asia/Kolkata"

    # Installation identity must stay persistent across requests.
    two = api_client.get("/api/v1/installation", headers=admin_headers)
    assert two.json()["installation_id"] == data["installation_id"]


def test_v1_auth_opaque_sessions_logout_and_rbac(api_client, admin_headers):
    faculty, password = _create_user(api_client, admin_headers, role="faculty")

    login = api_client.post(
        "/api/v1/auth/login",
        data={"username": faculty["username"], "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    assert token and "." not in token
    headers = {"Authorization": f"Bearer {token}"}

    # Server stores only the token hash, never the raw token.
    with SessionLocal() as db:
        session = db.query(AuthSession).filter(AuthSession.token_hash == token_hash(token)).first()
        assert session is not None
        assert session.token_hash != token
        assert session.revoked_at is None

    me = api_client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200 and me.json()["username"] == faculty["username"]
    # Same bearer session works on legacy routes during incremental migration.
    assert api_client.get("/api/auth/me", headers=headers).status_code == 200
    assert api_client.get("/api/v1/auth/users", headers=headers).status_code == 403

    logout = api_client.post("/api/v1/auth/logout", headers=headers)
    assert logout.status_code == 200, logout.text
    assert api_client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert api_client.get("/api/auth/me", headers=headers).status_code == 401

    with SessionLocal() as db:
        assert db.query(AuditLog).filter(AuditLog.action == "logout").count() >= 1


def test_login_rate_limiting_blocks_repeated_failures(api_client, admin_headers, monkeypatch):
    monkeypatch.setattr(settings, "login_max_attempts", 3)
    user, password = _create_user(api_client, admin_headers, role="student")
    key = user["username"].lower()

    for _ in range(3):
        failed = api_client.post(
            "/api/v1/auth/login",
            json={"username": user["username"], "password": "wrong-password"},
        )
        assert failed.status_code == 401

    blocked = api_client.post(
        "/api/v1/auth/login",
        json={"username": user["username"], "password": password},
    )
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers
    assert "Too many failed login attempts" in blocked.text

    with SessionLocal() as db:
        assert db.query(LoginAttempt).filter(LoginAttempt.username == key, LoginAttempt.success.is_(False)).count() == 3
        assert db.query(AuditLog).filter(AuditLog.action == "login_rate_limited").count() >= 1
        # Simulate lockout expiry, then correct password must succeed again.
        db.query(LoginAttempt).filter(LoginAttempt.username == key).delete(synchronize_session=False)
        db.commit()

    ok = api_client.post(
        "/api/v1/auth/login",
        json={"username": user["username"], "password": password},
    )
    assert ok.status_code == 200, ok.text


def test_admin_password_change_revokes_existing_sessions(api_client, admin_headers):
    faculty, password = _create_user(api_client, admin_headers, role="faculty")
    login = api_client.post("/api/v1/auth/login", json={"username": faculty["username"], "password": password})
    assert login.status_code == 200
    old_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert api_client.get("/api/v1/auth/me", headers=old_headers).status_code == 200

    updated = api_client.patch(
        f"/api/v1/auth/users/{faculty['user_id']}",
        headers=admin_headers,
        json={"password": "NewPhase1Pass123!"},
    )
    assert updated.status_code == 200, updated.text
    assert api_client.get("/api/v1/auth/me", headers=old_headers).status_code == 401

    relogin = api_client.post(
        "/api/v1/auth/login",
        json={"username": faculty["username"], "password": "NewPhase1Pass123!"},
    )
    assert relogin.status_code == 200, relogin.text
