from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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
from app.services import auth_service, settings_service


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure tables exist for local dev; production should use Alembic migrations.
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        ensure_default_lab(db)
        settings_service.ensure_installation(db)
        auth_service.ensure_roles(db)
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
    return app


app = create_app()
