import sys
import types
from pathlib import Path

FACULTY_DIR = Path(__file__).resolve().parents[1]
if str(FACULTY_DIR) not in sys.path:
    sys.path.insert(0, str(FACULTY_DIR))

import server_launcher  # noqa: E402


def test_env_template_exists():
    assert server_launcher.find_env_template().exists()


def test_ensure_env_file_generates_and_keeps_secret(tmp_path):
    env_file = server_launcher.ensure_env_file(tmp_path)
    first = env_file.read_text(encoding="utf-8")

    assert "SECRET_KEY=" in first
    secret = next(line.split("=", 1)[1] for line in first.splitlines() if line.startswith("SECRET_KEY="))
    assert secret
    assert secret not in server_launcher.SECRET_PLACEHOLDERS

    server_launcher.ensure_env_file(tmp_path)
    second = env_file.read_text(encoding="utf-8")
    assert second == first


def test_bootstrap_admin_does_not_forward_launcher_flags(monkeypatch):
    captured = {}

    def fake_main(argv=None):
        captured["argv"] = argv
        return 0

    monkeypatch.setitem(sys.modules, "bootstrap_admin", types.SimpleNamespace(main=fake_main))
    assert server_launcher.bootstrap_admin() == 0
    assert captured["argv"] == []


def test_parser_accepts_packaging_flags():
    args = server_launcher.build_parser().parse_args(
        ["--no-browser", "--bootstrap-admin", "--port", "9010"]
    )
    assert args.no_browser is True
    assert args.bootstrap_admin is True
    assert args.port == 9010


def test_packaged_app_serves_dashboard_assets_and_api_fallback(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    dashboard = tmp_path / "dist"
    (dashboard / "assets").mkdir(parents=True)
    (dashboard / "index.html").write_text("<!doctype html><title>KARE ULM</title>", encoding="utf-8")
    (dashboard / "kare-logo.png").write_bytes(b"\x89PNG\r\n\x1a\nfake-logo")
    (dashboard / "assets" / "app.js").write_text("console.log('ok')", encoding="utf-8")

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'launcher.db'}")
    monkeypatch.setenv("KARE_ULM_DASHBOARD_DIR", str(dashboard))
    monkeypatch.setenv("BACKUP_DIR", str(tmp_path / "backups"))

    app = server_launcher.build_app()
    with TestClient(app) as client:
        index = client.get("/")
        assert index.status_code == 200
        assert "KARE ULM" in index.text

        logo = client.get("/kare-logo.png")
        assert logo.status_code == 200
        assert logo.content.startswith(b"\x89PNG")

        spa_route = client.get("/login")
        assert spa_route.status_code == 200
        assert "<title>KARE ULM</title>" in spa_route.text

        assert client.get("/api/health").status_code == 200
        assert client.get("/api/does-not-exist").status_code == 404
        assert client.get("/ws/not-a-websocket").status_code == 404


def _make_db(path, marker):
    import sqlite3

    conn = sqlite3.connect(str(path))
    conn.execute("CREATE TABLE marker (value TEXT)")
    conn.execute("INSERT INTO marker VALUES (?)", (marker,))
    conn.commit()
    conn.close()


def _read_marker(path):
    import sqlite3

    conn = sqlite3.connect(str(path))
    try:
        return conn.execute("SELECT value FROM marker").fetchone()[0]
    finally:
        conn.close()


def test_apply_pending_restore_swaps_and_keeps_copy(tmp_path):
    live = tmp_path / "kare_ulm.db"
    _make_db(live, "old")
    (tmp_path / "kare_ulm.db-wal").write_bytes(b"wal")
    pending = tmp_path / "kare_ulm.db.restore-pending"
    _make_db(pending, "new")

    assert server_launcher.apply_pending_restore(live) is True
    assert _read_marker(live) == "new"
    assert not pending.exists()
    backups = list(tmp_path.glob("kare_ulm.db.pre-restore-*"))
    assert backups and _read_marker(backups[0]) == "old"
    assert list(tmp_path.glob("kare_ulm.db-wal.pre-restore-*"))


def test_apply_pending_restore_rejects_invalid_file(tmp_path):
    live = tmp_path / "kare_ulm.db"
    _make_db(live, "old")
    pending = tmp_path / "kare_ulm.db.restore-pending"
    pending.write_bytes(b"not a database")

    assert server_launcher.apply_pending_restore(live) is False
    assert _read_marker(live) == "old"
    assert not pending.exists()
    assert list(tmp_path.glob("kare_ulm.db.restore-rejected-*"))


def test_apply_pending_restore_noop_without_pending(tmp_path):
    live = tmp_path / "kare_ulm.db"
    _make_db(live, "old")
    assert server_launcher.apply_pending_restore(live) is False
    assert _read_marker(live) == "old"
