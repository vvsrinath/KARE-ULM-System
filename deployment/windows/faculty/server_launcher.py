"""Packaged launcher for the KARE ULM faculty backend and dashboard.

This script is bundled by ``build-faculty-server.ps1`` into
``KARE ULM Faculty Server.exe``. It:

- keeps local data in a per-user data directory (never beside the exe);
- generates a random SECRET_KEY on first run;
- serves the built React dashboard from the same origin as the API;
- can bootstrap the first admin account without a hardcoded password;
- does not embed any fixed lab IP, credentials, or student data.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

APP_NAME = "KARE ULM Faculty Server"
ENV_FILE_NAME = ".env"
ENV_TEMPLATE_NAME = "faculty-server.env.example"
DATA_DIR_ENV = "KARE_ULM_FACULTY_DATA_DIR"
DASHBOARD_DIR_ENV = "KARE_ULM_DASHBOARD_DIR"
SECRET_PLACEHOLDERS = {
    "",
    "changeme",
    "change-me",
    "change-this-in-production",
    "change-this-in-production-use-a-long-random-secret",
    "replace_with_generated_secret",
    "replace-with-generated-secret",
    "replace_with_generated_secret_here",
}


def resource_path(relative: str) -> Path:
    """Resolve a file that may be bundled by PyInstaller or run from source."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / relative
    return Path(__file__).resolve().parents[3] / relative


def default_data_dir() -> Path:
    override = os.environ.get(DATA_DIR_ENV, "").strip()
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))
    return base / "KARE ULM" / "Faculty Server"


def find_env_template() -> Path:
    candidates = [
        resource_path(ENV_TEMPLATE_NAME),
        resource_path(f"deployment/windows/faculty/{ENV_TEMPLATE_NAME}"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"Missing {ENV_TEMPLATE_NAME}; rebuild the installer")


def ensure_env_file(data_dir: Path) -> Path:
    """Create a safe local .env and replace placeholder secrets on first run."""
    target = data_dir / ENV_FILE_NAME
    template = find_env_template()

    if not target.exists():
        shutil.copyfile(template, target)
        try:
            target.chmod(0o600)
        except OSError:
            pass

    lines = target.read_text(encoding="utf-8").splitlines()
    secret_found = False
    changed = False
    for index, line in enumerate(lines):
        if not line.startswith("SECRET_KEY="):
            continue
        secret_found = True
        value = line.split("=", 1)[1].strip().strip("'\"")
        if value.lower() in SECRET_PLACEHOLDERS:
            lines[index] = f"SECRET_KEY={secrets.token_urlsafe(48)}"
            changed = True
        break

    if not secret_found:
        lines.append(f"SECRET_KEY={secrets.token_urlsafe(48)}")
        changed = True

    if changed:
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
        try:
            target.chmod(0o600)
        except OSError:
            pass

    return target


def dashboard_dir() -> Path:
    override = os.environ.get(DASHBOARD_DIR_ENV, "").strip()
    if override:
        return Path(override).expanduser()
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / "kare_ulm_dashboard"
    return resource_path("faculty-dashboard/dist")


def build_app():
    """Build the FastAPI app with the dashboard served from the same origin."""
    from fastapi import FastAPI
    from fastapi.responses import FileResponse, JSONResponse

    from app.main import create_app

    app: FastAPI = create_app()
    root = dashboard_dir().resolve()
    index_file = root / "index.html"
    reserved_prefixes = ("/api", "/ws", "/docs", "/redoc", "/openapi")

    if index_file.exists():

        @app.get("/{full_path:path}", include_in_schema=False)
        def dashboard_files(full_path: str):
            request_path = f"/{full_path}"
            if any(request_path == p or request_path.startswith(p + "/") for p in reserved_prefixes):
                return JSONResponse(status_code=404, content={"detail": "Not Found"})
            if full_path:
                candidate = (root / full_path).resolve()
                if root in candidate.parents and candidate.is_file():
                    return FileResponse(candidate)
            # Unknown non-API paths are client-side routes; serve the SPA entry.
            return FileResponse(index_file)

    else:

        @app.get("/", include_in_schema=False)
        def dashboard_missing():
            return JSONResponse(
                status_code=503,
                content={
                    "detail": (
                        "The faculty dashboard build is missing. "
                        f"Expected index.html at {root}"
                    )
                },
            )

    return app


def bootstrap_admin() -> int:
    """Prompt for and create/update the first local admin account."""
    try:
        from bootstrap_admin import main as bootstrap_main
    except ImportError as exc:
        print(
            "Admin bootstrap module is missing. Rebuild the installer from the latest source.",
            file=sys.stderr,
        )
        print(f"Import error: {exc}", file=sys.stderr)
        return 2
    return int(bootstrap_main([]) or 0)


_INSTANCE_LOCK_HANDLE = None


def acquire_instance_lock(data_dir: Path):
    """Ensure only one KARE ULM server runs per faculty PC (auto-start safe)."""
    global _INSTANCE_LOCK_HANDLE
    lock_path = data_dir / "server.lock"
    handle = lock_path.open("a+", encoding="utf-8")
    try:
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (OSError, BlockingIOError):
        handle.close()
        return None
    handle.write("running\n")
    handle.flush()
    _INSTANCE_LOCK_HANDLE = handle
    return handle


def server_already_running(host: str, port: int) -> bool:
    probe_host = "127.0.0.1" if host in {"0.0.0.0", "::", ""} else host
    import ssl as _ssl

    for scheme in ("https", "http"):
        try:
            context = _ssl._create_unverified_context() if scheme == "https" else None
            with urllib.request.urlopen(
                f"{scheme}://{probe_host}:{port}/api/v1/health", timeout=2, context=context
            ) as response:
                if response.status == 200 and b"KARE" in response.read():
                    return True
        except Exception:
            continue
    return False


def apply_pending_restore(live_path: Path) -> bool:
    """Apply a staged .restore-pending database at server (re)start.

    Safety: the pending file's SQLite integrity is verified first; the
    current live database (plus -wal/-shm) is moved aside to
    ``<name>.pre-restore-<timestamp>`` copies before the swap, so the
    previous state is always recoverable. Invalid pending files are
    renamed to ``.restore-rejected-<timestamp>`` and ignored.
    """
    import shutil as _shutil
    import sqlite3 as _sqlite3
    from datetime import datetime as _datetime

    pending = live_path.with_name(live_path.name + ".restore-pending")
    if not pending.exists():
        return False
    try:
        conn = _sqlite3.connect(str(pending))
        try:
            row = conn.execute("PRAGMA integrity_check").fetchone()
            result = (row[0] if row else "").lower()
        finally:
            conn.close()
        if result != "ok":
            raise ValueError(f"integrity_check={result}")
    except Exception as exc:
        stamp = _datetime.now().strftime("%Y%m%dT%H%M%S")
        rejected = live_path.with_name(f"{live_path.name}.restore-rejected-{stamp}")
        _shutil.move(str(pending), str(rejected))
        print(f"KARE ULM: staged restore rejected ({exc}); moved to {rejected}")
        return False

    stamp = _datetime.now().strftime("%Y%m%dT%H%M%S")
    for suffix in ("", "-wal", "-shm"):
        current = live_path.with_name(live_path.name + suffix)
        if current.exists():
            _shutil.move(str(current), str(current) + f".pre-restore-{stamp}")
    _shutil.move(str(pending), str(live_path))
    print(f"KARE ULM: staged restore applied; previous database kept as .pre-restore-{stamp} copy.")
    return True


def resolve_https_mode(args) -> tuple[bool, str | None, str | None]:
    """Decide HTTPS from --https / env / DB setting; return (use, cert, key)."""
    use_https = bool(getattr(args, "https", False)) or os.environ.get("KARE_ULM_HTTPS", "").strip().lower() in {"1", "true", "yes"}
    try:
        from app.database.session import SessionLocal
        from app.services import tls_service

        if not use_https:
            with SessionLocal() as db:
                use_https = tls_service.effective_tls_enabled(db)
        if use_https:
            cert, key = tls_service.cert_paths()
            if cert.exists() and key.exists():
                return True, str(cert), str(key)
            print("KARE ULM: TLS is enabled but no certificate was found; falling back to HTTP. Enable TLS from the Admin page first.")
            return False, None, None
    except Exception as exc:
        print(f"KARE ULM: could not check TLS setting ({exc}); using HTTP.")
        return False, None, None
    return use_https, None, None


def semester_action(action: str, *, build_id: str = "") -> int:
    """Print semester status, or archive + start a new semester build."""
    from app.database.seed import ensure_default_lab
    from app.database.session import Base, SessionLocal, engine
    from app.services import auth_service, semester_service, settings_service

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        ensure_default_lab(db)
        settings_service.ensure_installation(db)
        auth_service.ensure_roles(db)
        semester_service.ensure_active_cycle(db)
        if action == "status":
            print(json.dumps(semester_service.get_status(db), indent=2))
            return 0
        result = semester_service.archive_and_start_new_cycle(
            db, new_build_id=build_id or None
        )
        print(f"Semester archived to: {result['archive_path']}")
        print(f"New semester cycle: {result['new_cycle_id']} (build {result['status']['build_id']})")
        print(f"New semester ends: {result['status']['expires_at']}")
        return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kare-ulm-faculty", description=APP_NAME)
    parser.add_argument("--host", help="Bind address (default from .env / API_HOST)")
    parser.add_argument("--port", type=int, help="Port (default from .env / API_PORT)")
    parser.add_argument("--no-browser", action="store_true", help="Do not open the dashboard")
    parser.add_argument("--https", action="store_true", help="Serve HTTPS with the generated local certificate (see Admin page TLS)")
    parser.add_argument("--bootstrap-admin", action="store_true", help="Create/update an admin account")
    parser.add_argument("--check", action="store_true", help="Print install information and exit")
    parser.add_argument("--no-restart", action="store_true", help="Exit instead of supervising/restarting the server")
    parser.add_argument("--build-id", default="", help="Semester build ID stamped into this build (e.g. 2027-S1)")
    parser.add_argument("--semester-start", default="", help="Semester start date/time (ISO) stamped into this build")
    parser.add_argument("--semester-status", action="store_true", help="Print semester status JSON and exit")
    parser.add_argument("--archive-and-reset", action="store_true", help="Archive current semester and start a new one, then exit")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    data_dir = default_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    os.chdir(data_dir)
    env_file = ensure_env_file(data_dir)

    if getattr(sys, "frozen", False):
        backend_dir = resource_path(".")
        source_backend = resource_path("backend")
        if source_backend.is_dir():
            sys.path.insert(0, str(source_backend))
        sys.path.insert(0, str(backend_dir))
    else:
        sys.path.insert(0, str(resource_path("backend")))

    if args.bootstrap_admin:
        return bootstrap_admin()

    # Stamp this build's semester identity before app settings are imported.
    if args.build_id:
        os.environ["PRODUCT_BUILD_ID"] = args.build_id
    if args.semester_start:
        os.environ["SEMESTER_START_AT"] = args.semester_start

    if args.semester_status:
        return semester_action("status", build_id=args.build_id)
    if args.archive_and_reset:
        return semester_action("reset", build_id=args.build_id)

    app = build_app()

    from app.core.config import settings
    import uvicorn

    host = args.host or settings.api_host
    port = args.port or settings.api_port

    use_https, ssl_certfile, ssl_keyfile = resolve_https_mode(args)
    scheme = "https" if use_https else "http"

    print(f"{APP_NAME}")
    print(f"Data directory: {data_dir}")
    print(f"Configuration:  {env_file}")
    print(f"Dashboard:      {dashboard_dir()}")
    print(f"Listening on:   {scheme}://{host}:{port}")
    if use_https:
        try:
            from app.services.tls_service import load_certificate_info

            info = load_certificate_info()
            if info:
                print(f"TLS certificate SHA256: {info['fingerprint_display']}")
        except Exception:
            pass

    if args.check:
        return 0

    if acquire_instance_lock(data_dir) is None:
        print("KARE ULM Faculty Server is already running on this PC.")
        if not args.no_browser:
            browser_host = "127.0.0.1" if host in {"0.0.0.0", "::"} else host
            webbrowser.open(f"{scheme}://{browser_host}:{port}/")
        return 0

    if not args.no_browser:
        browser_host = "127.0.0.1" if host in {"0.0.0.0", "::"} else host
        threading.Timer(
            1.5,
            webbrowser.open,
            args=(f"{scheme}://{browser_host}:{port}/",),
        ).start()

    # Supervise: if the server exits unexpectedly (or the administrator
    # restarts it from the portal), restart it automatically so the
    # dashboard (and student PCs) reconnect after a PC restart/crash.
    while True:
        try:
            # Apply any staged restore BEFORE serving (portal Apply button
            # triggers a supervised restart, which lands here).
            try:
                from app.core.config import settings as _settings
                from app.services.backup_service import _resolve_sqlite_path as _resolve_db_path

                if apply_pending_restore(_resolve_db_path(_settings.database_url)):
                    from app.database.session import engine as _engine

                    _engine.dispose()
            except Exception as exc:  # never block startup on restore errors
                print(f"KARE ULM: staged restore check failed: {exc}", file=sys.stderr)
            config_kwargs: dict = {"host": host, "port": port, "log_level": "info"}
            if use_https and ssl_certfile and ssl_keyfile:
                config_kwargs["ssl_certfile"] = ssl_certfile
                config_kwargs["ssl_keyfile"] = ssl_keyfile
            config = uvicorn.Config(app, **config_kwargs)
            server = uvicorn.Server(config)
            app.state.uvicorn_server = server
            server.run()
        except KeyboardInterrupt:
            return 0
        except Exception as exc:  # noqa: BLE001 - supervisor must keep logging
            print(f"KARE ULM server exited with error: {exc}", file=sys.stderr)
        if args.no_restart or server_already_running(host, port):
            return 0
        print("KARE ULM server restarting in 2 seconds…")
        time.sleep(2)


if __name__ == "__main__":
    raise SystemExit(main())
