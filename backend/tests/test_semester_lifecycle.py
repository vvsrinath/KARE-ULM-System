"""Semester lifecycle: 6-month expiry lock, archive, and fresh reset."""

import hashlib
import json
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.core.config import settings
from app.database.session import SessionLocal
from app.models.semester import SemesterCycle
from app.security.auth import as_utc
from app.services import semester_service

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture()
def archive_dir(tmp_path, monkeypatch):
    path = tmp_path / "semester_archives"
    monkeypatch.setattr(settings, "archive_dir", str(path))
    monkeypatch.setattr(settings, "product_build_id", "")
    yield path


def _expire_active_cycle() -> SemesterCycle:
    with SessionLocal() as db:
        cycle = semester_service.ensure_active_cycle(db)
        cycle.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
        # Previous tests share this DB; clear any earlier archive so this
        # test archives into its own temp folder.
        cycle.status = "active"
        cycle.locked_at = None
        cycle.archived_at = None
        cycle.archive_path = None
        db.commit()
        db.refresh(cycle)
        return cycle


def test_add_months_calendar_clamping():
    assert semester_service.add_months(datetime(2026, 1, 31, tzinfo=timezone.utc), 6) == datetime(2026, 7, 31, tzinfo=timezone.utc)
    assert semester_service.add_months(datetime(2027, 1, 31, tzinfo=timezone.utc), 6) == datetime(2027, 7, 31, tzinfo=timezone.utc)
    assert semester_service.add_months(datetime(2026, 8, 31, tzinfo=timezone.utc), 6) == datetime(2027, 2, 28, tzinfo=timezone.utc)


def test_status_shows_full_six_month_countdown(api_client, archive_dir):
    res = api_client.get("/api/v1/semester/status")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["locked"] is False
    assert body["status"] == "active"
    assert body["days_remaining"] >= 170
    assert body["progress_percent"] < 5
    started = datetime.fromisoformat(body["started_at"])
    expires = datetime.fromisoformat(body["expires_at"])
    assert semester_service.add_months(started, 6) == expires
    # Public status must not leak the archive location.
    assert body["archive_path"] is None


def test_expired_semester_locks_student_work_but_allows_recovery(api_client, admin_headers, archive_dir):
    _expire_active_cycle()

    status = api_client.get("/api/v1/semester/status").json()
    assert status["locked"] is True
    assert status["days_remaining"] == 0

    # Student/lab work is stopped.
    create = api_client.post(
        "/api/operations/computers",
        headers=admin_headers,
        json={"name": f"Locked-PC-{uuid.uuid4().hex[:6]}", "status": "available"},
    )
    assert create.status_code == 423, create.text
    assert "SEMESTER_LOCKED" in create.text

    attendance = api_client.post(
        "/api/client/attendance",
        json={"device_id": "locked-device-1", "session_id": 1, "status": "present"},
    )
    assert attendance.status_code == 423, attendance.text

    # Recovery reads/exports and backups stay available.
    assert api_client.get("/api/v1/health").status_code == 200
    assert api_client.get("/api/reports/attendance.csv", headers=admin_headers).status_code == 200
    backup = api_client.post("/api/backups", headers=admin_headers)
    assert backup.status_code == 201, backup.text
    # Login still works for recovery.
    assert api_client.get("/api/v1/semester", headers=admin_headers).status_code == 200


def test_archive_writes_verified_backup_exports_and_manifest(api_client, admin_headers, archive_dir):
    _expire_active_cycle()
    res = api_client.post("/api/v1/semester/archive", headers=admin_headers)
    assert res.status_code == 200, res.text
    body = res.json()
    folder = Path(body["archive_path"])
    assert folder.exists()
    assert "manifest.json" in body["files"]
    assert "database-backup.db" in body["files"]
    assert "attendance.csv" in body["files"]
    assert "students.csv" in body["files"]

    # Backup is a valid SQLite database.
    conn = sqlite3.connect(str(folder / "database-backup.db"))
    try:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        conn.close()

    # users.csv must never contain password hashes.
    users_csv = (folder / "users.csv").read_text(encoding="utf-8")
    assert "password_hash" not in users_csv
    assert "$argon2id$" not in users_csv

    # Manifest checksums verify.
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["cycle_id"] == body["cycle_id"]
    for entry in manifest["files"]:
        data = (folder / entry["file"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == entry["sha256"]
        assert len(data) == entry["size_bytes"]

    # Archiving again is idempotent (same folder).
    again = api_client.post("/api/v1/semester/archive", headers=admin_headers)
    assert again.status_code == 200
    assert again.json()["archive_path"] == body["archive_path"]

    # Archives list endpoint sees it.
    listing = api_client.get("/api/v1/semester/archives", headers=admin_headers)
    assert listing.status_code == 200
    assert any(item["cycle_id"] == body["cycle_id"] for item in listing.json()["items"])


def test_archive_and_reset_starts_fresh_semester(api_client, admin_headers, admin_credentials, archive_dir):
    admin_username, admin_password = admin_credentials
    _expire_active_cycle()

    # Seed semester data directly (writes are locked after expiry).
    from app.models.academic import Department

    with SessionLocal() as db:
        db.add(Department(code=f"DX{uuid.uuid4().hex[:4]}", name="Archive Dept"))
        db.commit()

    res = api_client.post(
        "/api/v1/semester/archive-and-reset",
        headers=admin_headers,
        json={"new_build_id": "2027-S1"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["status"]["locked"] is False
    assert body["status"]["build_id"] == "2027-S1"
    assert body["status"]["days_remaining"] >= 170
    assert Path(body["archive_path"]).exists()

    with SessionLocal() as db:
        assert db.query(Department).filter(Department.name == "Archive Dept").count() == 0
        cycles = db.query(SemesterCycle).order_by(SemesterCycle.id.asc()).all()
        assert cycles[-2].status == "superseded"
        assert cycles[-1].status == "active"
        assert cycles[-1].previous_cycle_id == cycles[-2].cycle_id

    # Dashboard is fresh: work is allowed again and the preserved admin can
    # sign in with the same credentials (sessions were revoked by reset).
    login = api_client.post("/api/v1/auth/login", json={"username": admin_username, "password": admin_password})
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    created = api_client.post(
        "/api/operations/computers",
        headers=headers,
        json={"name": f"Fresh-PC-{uuid.uuid4().hex[:6]}", "status": "available"},
    )
    assert created.status_code == 201, created.text


def test_failed_archive_aborts_reset_and_keeps_data(api_client, admin_headers, tmp_path, monkeypatch):
    _expire_active_cycle()
    from app.models.academic import Department

    with SessionLocal() as db:
        db.add(Department(code=f"KEEP{uuid.uuid4().hex[:4]}", name="Keep Me Dept"))
        db.commit()

    blocker = tmp_path / "not-a-folder"
    blocker.write_text("x", encoding="utf-8")
    monkeypatch.setattr(settings, "archive_dir", str(blocker))

    res = api_client.post("/api/v1/semester/archive-and-reset", headers=admin_headers, json={})
    assert res.status_code == 500, res.text

    with SessionLocal() as db:
        assert db.query(Department).filter(Department.name == "Keep Me Dept").count() == 1


def test_new_build_rollover_archives_previous_cycle(api_client, admin_headers, archive_dir, monkeypatch):
    with SessionLocal() as db:
        old = semester_service.ensure_active_cycle(db)
        old_build = old.build_id
    monkeypatch.setattr(settings, "product_build_id", "2099-NEW")
    with SessionLocal() as db:
        result = semester_service.maybe_rollover_for_new_build(db)
    assert result is not None
    assert result["previous_cycle_id"] != result["new_cycle_id"]
    assert result["status"]["build_id"] == "2099-NEW"
    assert old_build != "2099-NEW"


def test_pwa_assets_exist_and_are_registered():
    manifest = json.loads((REPO_ROOT / "faculty-dashboard" / "public" / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert manifest["short_name"] == "KARE ULM"
    assert manifest["display"] == "standalone"
    assert (REPO_ROOT / "faculty-dashboard" / "public" / "sw.js").exists()
    assert (REPO_ROOT / "faculty-dashboard" / "public" / "offline.html").exists()
    sw_text = (REPO_ROOT / "faculty-dashboard" / "public" / "sw.js").read_text(encoding="utf-8")
    assert "kare-ulm-v5" in sw_text
    assert "/offline.html" in sw_text
    assert (REPO_ROOT / "faculty-dashboard" / "public" / "icon-512.png").exists()
    main_tsx = (REPO_ROOT / "faculty-dashboard" / "src" / "main.tsx").read_text(encoding="utf-8")
    assert "serviceWorker" in main_tsx
    assert "ErrorBoundary" in main_tsx
    index_html = (REPO_ROOT / "faculty-dashboard" / "index.html").read_text(encoding="utf-8")
    assert "manifest.webmanifest" in index_html
