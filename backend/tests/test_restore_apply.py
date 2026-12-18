"""Staged restore apply: endpoint validation + launcher swap behaviour."""

from pathlib import Path

from app.core.config import settings
from app.services.backup_service import _resolve_sqlite_path


def _pending_path() -> Path:
    live = _resolve_sqlite_path(settings.database_url)
    return live.with_name(live.name + ".restore-pending")


def test_apply_restore_without_staged_file_404s(api_client, admin_headers):
    pending = _pending_path()
    if pending.exists():
        pending.unlink()
    res = api_client.post("/api/v1/admin/apply-restore", headers=admin_headers)
    assert res.status_code == 404


def test_apply_restore_endpoint_validates_staged_file(api_client, admin_headers):
    pending = _pending_path()
    try:
        created = api_client.post("/api/backups", headers=admin_headers)
        assert created.status_code == 201, created.text
        staged = api_client.post(f"/api/backups/{created.json()['id']}/restore", headers=admin_headers)
        assert staged.status_code == 200, staged.text
        assert pending.exists()

        res = api_client.post("/api/v1/admin/apply-restore", headers=admin_headers)
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["applied_on_restart"] is True
        # TestClient has no supervisor attached: swap happens at launcher restart.
        assert body["supervised"] is False
        # File is NOT swapped by the endpoint itself.
        assert pending.exists()
    finally:
        if pending.exists():
            pending.unlink()
