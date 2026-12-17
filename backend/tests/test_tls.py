"""Local TLS: certificate generation, enable/disable, download, status."""

import io

import pytest

from app.core.config import settings
from app.services import tls_service


@pytest.fixture()
def tls_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "tls_dir", str(tmp_path / "certs"))
    monkeypatch.setattr(settings, "tls_enabled", False)
    return tmp_path / "certs"


def test_generate_certificate_has_sans_and_fingerprint(tls_dir):
    cert_path, key_path = tls_service.generate_certificate()
    assert cert_path.exists() and key_path.exists()
    info = tls_service.load_certificate_info()
    assert info is not None
    assert len(info["fingerprint_sha256"]) == 64
    assert info["fingerprint_display"].count(":") == 31
    assert "localhost" in info["sans"]
    assert "127.0.0.1" in info["sans"]
    assert info["certificate_present"] is True


def test_tls_enable_status_disable_and_download(api_client, admin_headers, tls_dir):
    status0 = api_client.get("/api/v1/tls/status", headers=admin_headers)
    assert status0.status_code == 200
    assert status0.json()["configured"] is False

    enabled = api_client.post("/api/v1/tls/enable", headers=admin_headers)
    assert enabled.status_code == 200, enabled.text
    body = enabled.json()
    assert body["enabled"] is True
    assert body["configured"] is True
    assert body["serve_https_on_restart"] is True
    assert len(body["fingerprint_sha256"]) == 64

    cert = api_client.get("/api/v1/tls/certificate", headers=admin_headers)
    assert cert.status_code == 200
    assert b"BEGIN CERTIFICATE" in cert.content

    disabled = api_client.post("/api/v1/tls/disable", headers=admin_headers)
    assert disabled.status_code == 200
    assert disabled.json()["enabled"] is False
    # Certificate files are retained for re-enable.
    assert disabled.json()["configured"] is True


def test_tls_endpoints_require_roles(api_client, admin_headers):
    assert api_client.get("/api/v1/tls/status").status_code == 401
    assert api_client.post("/api/v1/tls/enable").status_code == 401
    assert api_client.get("/api/v1/tls/certificate", headers=admin_headers).status_code in {200, 404}
