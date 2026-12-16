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
import os
import secrets
import shutil
import sys
import threading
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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kare-ulm-faculty", description=APP_NAME)
    parser.add_argument("--host", help="Bind address (default from .env / API_HOST)")
    parser.add_argument("--port", type=int, help="Port (default from .env / API_PORT)")
    parser.add_argument("--no-browser", action="store_true", help="Do not open the dashboard")
    parser.add_argument("--bootstrap-admin", action="store_true", help="Create/update an admin account")
    parser.add_argument("--check", action="store_true", help="Print install information and exit")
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

    app = build_app()

    from app.core.config import settings
    import uvicorn

    host = args.host or settings.api_host
    port = args.port or settings.api_port

    print(f"{APP_NAME}")
    print(f"Data directory: {data_dir}")
    print(f"Configuration:  {env_file}")
    print(f"Dashboard:      {dashboard_dir()}")
    print(f"Listening on:   http://{host}:{port}")

    if args.check:
        return 0

    if not args.no_browser:
        browser_host = "127.0.0.1" if host in {"0.0.0.0", "::"} else host
        threading.Timer(
            1.5,
            webbrowser.open,
            args=(f"http://{browser_host}:{port}/",),
        ).start()

    uvicorn.run(app, host=host, port=port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
