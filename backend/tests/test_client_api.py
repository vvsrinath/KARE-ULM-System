import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.database.session import SessionLocal
from app.main import create_app
from app.models.system import AuditLog

DEVICE = {
    "device_id": "pc-test-device-0001",
    "device_name": "Test Student PC",
    "os_info": "Linux 6.0 (x86_64)",
    "app_version": "0.1.0",
}


@pytest.fixture()
def client():
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_client_config_exposes_branding_and_flags(client):
    body = client.get("/api/client/config").json()
    assert body["short_name"] == "KARE ULM"
    assert "Kalasalingam Academy" in body["institution"]
    assert "University Lab Monitoring and Management System" in body["system_name"]
    assert body["features"]["device_enrollment"] is True
    assert body["features"]["attendance"] is False
    assert "enrollment_code" not in body


def test_enroll_status_heartbeat_and_audit(client):
    enrolled = client.post("/api/client/devices/enroll", json=DEVICE)
    assert enrolled.status_code == 200
    assert enrolled.json()["status"] == "approved"

    status = client.get(f"/api/client/devices/{DEVICE['device_id']}")
    assert status.status_code == 200
    assert status.json()["device_id"] == DEVICE["device_id"]

    heartbeat = client.post(f"/api/client/devices/{DEVICE['device_id']}/heartbeat")
    assert heartbeat.status_code == 200
    assert heartbeat.json()["status"] == "approved"

    with SessionLocal() as db:
        assert (
            db.query(AuditLog)
            .filter(
                AuditLog.actor_id == DEVICE["device_id"],
                AuditLog.action == "device_enrolled",
            )
            .count()
            >= 1
        )


def test_invalid_device_id_is_rejected(client):
    bad = {"device_id": "bad id!", "device_name": "Bad PC"}
    res = client.post("/api/client/devices/enroll", json=bad)
    assert res.status_code == 422


def test_enrollment_code_is_required_when_configured(client, monkeypatch):
    monkeypatch.setattr(settings, "student_enrollment_code", "lab-code-123")
    device = {**DEVICE, "device_id": "pc-code-test-0001"}

    assert client.get("/api/client/config").json()["enrollment_code_required"] is True

    wrong = client.post("/api/client/devices/enroll", json={**device, "enrollment_code": "wrong"})
    assert wrong.status_code == 401

    correct = client.post("/api/client/devices/enroll", json={**device, "enrollment_code": "lab-code-123"})
    assert correct.status_code == 200

    missing = client.get("/api/client/devices/pc-never-enrolled")
    assert missing.status_code == 404
