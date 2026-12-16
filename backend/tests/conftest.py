import os
import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure backend package is importable
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Use an isolated test database before importing app settings
TEST_DB = BACKEND_DIR / "test_kare_ulm.db"
for suffix in ("", "-shm", "-wal"):
    stale = Path(str(TEST_DB) + suffix)
    if stale.exists():
        stale.unlink()

os.environ.setdefault("DATABASE_URL", f"sqlite:///{TEST_DB.as_posix()}")
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("BACKUP_DIR", str(BACKEND_DIR / "test_backups"))


@pytest.fixture()
def api_client():
    from app.main import create_app

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def admin_credentials(api_client):
    from app.database.seed import ensure_default_lab
    from app.database.session import SessionLocal
    from app.schemas.auth import UserCreate
    from app.services import auth_service

    username = f"admin_{uuid.uuid4().hex[:8]}"
    password = "AdminPass123!"
    with SessionLocal() as db:
        ensure_default_lab(db)
        auth_service.create_user(
            db,
            UserCreate(
                username=username,
                full_name="Test Administrator",
                password=password,
                role="admin",
            ),
        )
    return username, password


@pytest.fixture()
def admin_token(api_client, admin_credentials):
    username, password = admin_credentials
    res = api_client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


@pytest.fixture()
def admin_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}
