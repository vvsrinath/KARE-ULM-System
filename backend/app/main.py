import os
import re
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app import models  # noqa: F401
from app.api.academic import router as academic_router
from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.backups import router as backups_router
from app.api.client import router as client_router
from app.api.client_operations import router as client_operations_router
from app.api.health import router as health_router
from app.api.monitoring import router as monitoring_router
from app.api.operations import router as operations_router
from app.api.reports import router as reports_router
from app.api.students import router as students_router
from app.api.v1.router import router as v1_router
from app.core.config import settings
from app.database.seed import ensure_default_lab
from app.database.session import Base, SessionLocal, engine
from app.services import auth_service, semester_service, settings_service

# Mutations allowed while a semester is locked (recovery actions only).
_LOCK_ALLOWED_PREFIXES = (
    "/api/v1/auth/login",
    "/api/auth/login",
    "/api/v1/auth/logout",
    "/api/auth/logout",
    "/api/v1/semester/archive",
    "/api/v1/semester/archive-and-reset",
    "/api/backups",
    "/api/v1/admin/sheets",
    "/api/v1/licence/import",
    "/api/v1/setup/admin",
)
_HEARTBEAT_RE = re.compile(r"^/api/client/devices/[^/]+/heartbeat$")


class SemesterLockMiddleware(BaseHTTPMiddleware):
    """After the 6-month semester expires, student work stops (HTTP 423).

    Reads, exports, backups, auth and the archive/reset recovery actions
    stay available so an administrator can save the old semester and start
    the new one from the dashboard.
    """

    async def dispatch(self, request: Request, call_next):
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            path = request.url.path
            if path.startswith("/api/") and not _lock_allowed(path):
                db = SessionLocal()
                try:
                    status = semester_service.evaluate(db)
                finally:
                    db.close()
                if status["locked"]:
                    return JSONResponse(
                        status_code=423,
                        content={
                            "detail": semester_service.LOCKED_DETAIL,
                            "code": "SEMESTER_LOCKED",
                            "expires_at": status["expires_at"],
                        },
                    )
        return await call_next(request)


def _lock_allowed(path: str) -> bool:
    if any(path == p or path.startswith(p + "/") for p in _LOCK_ALLOWED_PREFIXES):
        return True
    return bool(_HEARTBEAT_RE.match(path))


def dashboard_root() -> Path | None:
    override = os.environ.get("KARE_ULM_DASHBOARD_DIR", "").strip() or settings.dashboard_dir
    candidates: list[Path] = []
    if override:
        candidates.append(Path(override).expanduser())
    frozen_base = getattr(sys, "_MEIPASS", None)
    if frozen_base:
        candidates.append(Path(frozen_base) / "kare_ulm_dashboard")
    repo_root = Path(__file__).resolve().parents[2]
    candidates.append(repo_root / "faculty-dashboard" / "dist")
    candidates.append(Path.cwd() / "faculty-dashboard" / "dist")
    for candidate in candidates:
        if (candidate / "index.html").exists():
            return candidate.resolve()
    return None


def _register_dashboard(app: FastAPI) -> None:
    """Serve the built PWA from the same origin as the API (no npm needed)."""
    root = dashboard_root()
    if root is None:
        return
    index_file = root / "index.html"
    reserved = ("/api", "/ws")

    @app.get("/{full_path:path}", include_in_schema=False)
    def dashboard_files(full_path: str):
        if any(full_path == p.strip("/") or full_path.startswith(p.strip("/") + "/") for p in reserved):
            return JSONResponse(status_code=404, content={"detail": "Not Found"})
        if full_path:
            candidate = (root / full_path).resolve()
            if (candidate == root or root in candidate.parents) and candidate.is_file():
                return FileResponse(candidate)
        return FileResponse(index_file)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure tables exist for local dev; production should use Alembic migrations.
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        ensure_default_lab(db)
        settings_service.ensure_installation(db)
        auth_service.ensure_roles(db)
        semester_service.ensure_active_cycle(db)
        # New semester build installed? Archive the old semester and reset.
        try:
            semester_service.maybe_rollover_for_new_build(db)
        except Exception as exc:  # never block startup on rollover failure
            print(f"KARE ULM: new-build semester rollover failed: {exc}")
        # Expired semesters auto-archive to the local archive folder.
        semester_service.auto_archive_if_expired(db)
    yield


def create_app() -> FastAPI:
    description = (
        f"{settings.institution_name}, {settings.former_institution_name}. "
        f"{settings.system_name}. Offline, LAN-only laboratory management."
    )
    app = FastAPI(
        title=settings.app_name,
        description=description,
        version=settings.product_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(SemesterLockMiddleware)

    app.include_router(health_router)
    app.include_router(v1_router)
    app.include_router(auth_router)
    app.include_router(admin_router)
    app.include_router(academic_router)
    app.include_router(students_router)
    app.include_router(operations_router)
    app.include_router(client_operations_router)
    app.include_router(client_router)
    app.include_router(reports_router)
    app.include_router(backups_router)
    app.include_router(monitoring_router)
    _register_dashboard(app)
    return app


app = create_app()
