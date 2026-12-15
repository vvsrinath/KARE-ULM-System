from fastapi.testclient import TestClient

from app.core.branding import INSTITUTION_NAME, SYSTEM_NAME
from app.main import create_app


def test_health_endpoint_returns_ok():
    app = create_app()
    with TestClient(app) as client:
        res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "kare-ulm-api"
    assert body["database"]["connected"] is True
    assert body["database"]["engine"] == "sqlite"


def test_health_endpoint_has_lab_id():
    app = create_app()
    with TestClient(app) as client:
        res = client.get("/api/health")
    body = res.json()
    assert "lab_id" in body
    assert isinstance(body["lab_id"], str)


def test_health_endpoint_includes_official_kare_ulm_branding():
    app = create_app()
    with TestClient(app) as client:
        body = client.get("/api/health").json()

    assert "KARE" in body["software_name"]
    assert "KLU" in body["software_name"]
    assert "ULM" in body["software_name"]
    assert body["institution"] == INSTITUTION_NAME
    assert body["system_name"] == SYSTEM_NAME
