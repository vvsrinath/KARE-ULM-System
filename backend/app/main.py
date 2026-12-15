from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401
from app.api.client import router as client_router
from app.api.health import router as health_router
from app.core.config import settings
from app.database.session import Base, engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure tables exist for local dev; production should use Alembic migrations.
    Base.metadata.create_all(bind=engine)
    yield


def create_app() -> FastAPI:
    description = (
        f"{settings.institution_name}, {settings.former_institution_name}. "
        f"{settings.system_name}. Offline, LAN-only laboratory management."
    )
    app = FastAPI(
        title=settings.app_name,
        description=description,
        version="0.1.0",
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
    app.include_router(client_router)
    return app


app = create_app()
