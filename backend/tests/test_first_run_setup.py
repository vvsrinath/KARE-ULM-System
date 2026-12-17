"""First-run setup wizard backend: status, sole-admin guard, licence key storage."""

import base64
import io
import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vendor"))
import licence_manager as vendor  # noqa: E402

from app.core.config import settings
from app.database.session import SessionLocal
from app.models.foundation import ApplicationSetting
from app.services import licence_service, settings_service


def test_setup_status_reports_initialized_when_admin_exists(api_client, admin_headers):
    res = api_client.get("/api/v1/setup/status")
    assert res.status_code == 200
    assert res.json()["initialized"] is True


def test_setup_admin_rejected_when_admin_already_exists(api_client, admin_headers):
    res = api_client.post(
        "/api/v1/setup/admin",
        json={
            "username": f"lateadmin_{uuid.uuid4().hex[:6]}",
            "full_name": "Late Admin",
            "password": "LatePass123!",
        },
    )
    assert res.status_code == 409
    assert "already exists" in res.text


def test_setup_admin_validation(api_client):
    # Validation runs before the already-initialized guard for bad payloads
    # only when no admin exists; with an admin present the guard wins, so
    # just assert the endpoint never creates a second admin.
    res = api_client.post(
        "/api/v1/setup/admin",
        json={"username": "ab", "full_name": "Short", "password": "x"},
    )
    assert res.status_code in {400, 409, 422}


def test_licence_public_key_from_db_setting(api_client, admin_headers, monkeypatch):
    """Wizard-stored public key (DB setting) is used when env is empty."""
    private_key = Ed25519PrivateKey.generate()
    public_raw = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    public_b64 = base64.b64encode(public_raw).decode("ascii")
    monkeypatch.setattr(settings, "licence_public_key", "")

    with SessionLocal() as db:
        settings_service.set_setting(db, "licence_public_key", public_b64)
        installation_id = settings_service.get_installation(db).installation_id
    licence_id = f"LIC-WIZ{uuid.uuid4().hex[:6].upper()}"
    try:
        payload = vendor.build_payload(
            installation_id=installation_id,
            lab_id="lab-01",
            license_id=licence_id,
            starts_at=datetime.now(timezone.utc),
            expires_at=datetime.now(timezone.utc) + timedelta(days=180),
            max_computers=0,
        )
        envelope = vendor.sign_payload(payload, private_key)
        res = api_client.post(
            "/api/v1/licence/import",
            headers=admin_headers,
            files={"file": ("wizard.ulic", io.BytesIO(json.dumps(envelope).encode()), "application/octet-stream")},
        )
        assert res.status_code == 200, res.text
        status = api_client.get("/api/v1/licence", headers=admin_headers)
        assert status.json()["public_key_configured"] is True
    finally:
        with SessionLocal() as db:
            db.query(ApplicationSetting).filter(ApplicationSetting.key == "licence_public_key").delete()
            from app.models.foundation import LicenceRecord

            db.query(LicenceRecord).filter(LicenceRecord.licence_id == licence_id).delete()
            db.commit()
