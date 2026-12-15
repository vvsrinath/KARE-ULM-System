from fastapi.testclient import TestClient

from app.main import create_app


def test_health_endpoint_returns_ok():
    app = create_app()
    with TestClient(app) as client:
        res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "unilab-access-api"
    assert body["database"]["connected"] is True
    assert body["database"]["engine"] == "sqlite"


def test_health_endpoint_has_lab_id():
    app = create_app()
    with TestClient(app) as client:
        res = client.get("/api/health")
    body = res.json()
    assert "lab_id" in body
    assert isinstance(body["lab_id"], str)
