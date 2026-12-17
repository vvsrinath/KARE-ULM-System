"""Phase 8: vendor Ed25519 licence import/verify, grace, clock guard."""

import base64
import io
import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vendor"))

import licence_manager as vendor  # noqa: E402

from app.core.config import settings
from app.database.session import SessionLocal
from app.services import licence_service, semester_service, settings_service


@pytest.fixture()
def vendor_key(monkeypatch):
    private_key = Ed25519PrivateKey.generate()
    from cryptography.hazmat.primitives import serialization

    public_raw = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    monkeypatch.setattr(settings, "licence_public_key", base64.b64encode(public_raw).decode("ascii"))
    monkeypatch.setattr(settings, "licence_grace_days", 0)
    return private_key


def _licence_file(private_key, *, installation_id, lab_id="lab-01", kind="issue",
                  license_id=None, starts=None, expires=None, months=6, max_computers=0):
    payload = vendor.build_payload(
        installation_id=installation_id,
        lab_id=lab_id,
        kind=kind,
        license_id=license_id or f"LIC-{uuid.uuid4().hex[:8].upper()}",
        starts_at=starts,
        months=months,
        expires_at=expires,
        max_computers=max_computers,
    )
    envelope = vendor.sign_payload(payload, private_key)
    return json.dumps(envelope).encode(), payload


def _installation_id(db) -> str:
    return settings_service.get_installation(db).installation_id


def _expire_cycle():
    with SessionLocal() as db:
        cycle = semester_service.ensure_active_cycle(db)
        snapshot = {
            "expires_at": cycle.expires_at,
            "status": cycle.status,
            "locked_at": cycle.locked_at,
            "archived_at": cycle.archived_at,
            "archive_path": cycle.archive_path,
        }
        cycle.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
        cycle.status = "active"
        cycle.locked_at = None
        cycle.archived_at = None
        cycle.archive_path = None
        db.commit()
    return snapshot


def _restore_cycle(snapshot):
    with SessionLocal() as db:
        cycle = semester_service.ensure_active_cycle(db)
        for key, value in snapshot.items():
            setattr(cycle, key, value)
        db.add(cycle)
        db.commit()


def _import(client, headers, content: bytes):
    return client.post(
        "/api/v1/licence/import",
        headers=headers,
        files={"file": ("licence.ulic", io.BytesIO(content), "application/octet-stream")},
    )


def test_vendor_sign_verify_roundtrip(api_client, vendor_key):
    with SessionLocal() as db:
        inst = _installation_id(db)
    content, payload = _licence_file(vendor_key, installation_id=inst)
    envelope = json.loads(content)
    assert vendor.verify_envelope(envelope, settings.licence_public_key) is True
    assert envelope["payload"]["installation_id"] == inst


def test_valid_licence_unlocks_expired_semester(api_client, admin_headers, vendor_key):
    snapshot = _expire_cycle()
    try:
        _valid_licence_unlocks_expired_semester(api_client, admin_headers, vendor_key)
    finally:
        _restore_cycle(snapshot)


def _valid_licence_unlocks_expired_semester(api_client, admin_headers, vendor_key):
    with SessionLocal() as db:
        inst = _installation_id(db)
    assert api_client.get("/api/v1/semester/status").json()["locked"] is True

    content, payload = _licence_file(vendor_key, installation_id=inst, months=6)
    res = _import(api_client, admin_headers, content)
    assert res.status_code == 200, res.text
    assert res.json()["status"] == "active"

    status = api_client.get("/api/v1/semester/status").json()
    assert status["locked"] is False
    assert status["licence_valid"] is True
    assert status["licence_status"] == "active"

    detail = api_client.get("/api/v1/licence", headers=admin_headers)
    assert detail.status_code == 200
    assert detail.json()["public_key_configured"] is True


def test_tampered_and_wrong_installation_licences_rejected(api_client, admin_headers, vendor_key):
    with SessionLocal() as db:
        inst = _installation_id(db)
    content, payload = _licence_file(vendor_key, installation_id=inst)
    envelope = json.loads(content)
    envelope["payload"]["max_computers"] = 9999  # tamper after signing
    tampered = _import(api_client, admin_headers, json.dumps(envelope).encode())
    assert tampered.status_code == 400
    assert "signature" in tampered.text.lower()

    wrong_inst, _ = _licence_file(vendor_key, installation_id="inst_other_installation")
    wrong = _import(api_client, admin_headers, wrong_inst)
    assert wrong.status_code == 409


def test_expired_and_over_limit_licences_rejected(api_client, admin_headers, vendor_key, tmp_path):
    with SessionLocal() as db:
        inst = _installation_id(db)
    past = datetime.now(timezone.utc) - timedelta(days=30)
    expired, _ = _licence_file(vendor_key, installation_id=inst, starts=past, expires=past + timedelta(days=1))
    res = _import(api_client, admin_headers, expired)
    assert res.status_code == 400 and "expired" in res.text.lower()

    # One approved device exists in this shared DB history likely >0; use a
    # limit of 0 computers with explicit max 0 means unlimited, so use a
    # licence whose limit is below the approved count via a device row.
    from app.models.device import StudentDevice

    device_id = f"lic-device-{uuid.uuid4().hex[:8]}"
    with SessionLocal() as db:
        db.add(StudentDevice(device_id=device_id, device_name="Licence PC", lab_id="lab-01", status="approved",
                             enrolled_at=datetime.now(timezone.utc)))
        db.commit()
    try:
        limited, _ = _licence_file(vendor_key, installation_id=inst, max_computers=0)
        # max_computers=1 may still be >= approved count in a fresh DB; create enough devices.
        with SessionLocal() as db:
            for i in range(3):
                db.add(StudentDevice(
                    device_id=f"lic-extra-{uuid.uuid4().hex[:8]}-{i}", device_name=f"Licence PC {i}",
                    lab_id="lab-01", status="approved", enrolled_at=datetime.now(timezone.utc),
                ))
            db.commit()
        constricted, _ = _licence_file(vendor_key, installation_id=inst, max_computers=1)
        res2 = _import(api_client, admin_headers, constricted)
        assert res2.status_code == 409, res2.text
    finally:
        with SessionLocal() as db:
            db.query(StudentDevice).filter(StudentDevice.device_id == device_id).delete()
            db.commit()


def test_grace_period_and_suspend(api_client, admin_headers, vendor_key, monkeypatch):
    snapshot = _expire_cycle()
    try:
        _grace_period_and_suspend(api_client, admin_headers, vendor_key, monkeypatch)
    finally:
        _restore_cycle(snapshot)


def _grace_period_and_suspend(api_client, admin_headers, vendor_key, monkeypatch):
    with SessionLocal() as db:
        inst = _installation_id(db)
    now = datetime.now(timezone.utc)
    content, payload = _licence_file(
        vendor_key, installation_id=inst, starts=now - timedelta(days=10), expires=now - timedelta(days=2)
    )
    monkeypatch.setattr(settings, "licence_grace_days", 0)
    assert _import(api_client, admin_headers, content).status_code == 400

    monkeypatch.setattr(settings, "licence_grace_days", 7)
    ok = _import(api_client, admin_headers, content)
    assert ok.status_code == 200, ok.text
    assert api_client.get("/api/v1/semester/status").json()["locked"] is False

    suspend, _ = _licence_file(
        vendor_key, installation_id=inst, kind="suspend", license_id=payload["license_id"] + "-SUS",
        starts=now, expires=now + timedelta(days=6),
    )
    suspended = _import(api_client, admin_headers, suspend)
    assert suspended.status_code == 200, suspended.text
    assert suspended.json()["status"] == "suspended"
    status = api_client.get("/api/v1/semester/status").json()
    assert status["locked"] is True
    assert status["licence_status"] == "suspended"


def test_import_without_public_key_configured(api_client, admin_headers, monkeypatch):
    monkeypatch.setattr(settings, "licence_public_key", "")
    res = _import(api_client, admin_headers, b'{"algorithm":"Ed25519","payload":{},"signature":"AA=="}')
    assert res.status_code == 503


def test_clock_rollback_guard_locks_using_high_water_mark(api_client, admin_headers):
    original = {}
    with SessionLocal() as db:
        cycle = semester_service.ensure_active_cycle(db)
        original = {
            "expires_at": cycle.expires_at,
            "status": cycle.status,
            "locked_at": cycle.locked_at,
            "archived_at": cycle.archived_at,
            "archive_path": cycle.archive_path,
        }
        cycle.expires_at = datetime.now(timezone.utc) + timedelta(days=2)
        cycle.status = "active"
        cycle.locked_at = None
        cycle.archived_at = None
        cycle.archive_path = None
        db.commit()
        settings_service.set_setting(
            db, "clock_high_water_mark", (datetime.now(timezone.utc) + timedelta(days=10)).isoformat()
        )
    try:
        status = api_client.get("/api/v1/semester/status").json()
        assert status["clock_rollback_detected"] is True
        assert status["locked"] is True
        with SessionLocal() as db:
            from app.models.system import AuditLog

            assert db.query(AuditLog).filter_by(action="clock_rollback_detected").count() >= 1
    finally:
        # Shared suite DB: restore cycle + clock so later tests see a fresh semester.
        with SessionLocal() as db:
            cycle = semester_service.ensure_active_cycle(db)
            for key, value in original.items():
                setattr(cycle, key, value)
            db.add(cycle)
            db.commit()
            settings_service.set_setting(db, "clock_high_water_mark", datetime.now(timezone.utc).isoformat())
            settings_service.set_setting(db, "clock_rollback_flagged_for", "")
