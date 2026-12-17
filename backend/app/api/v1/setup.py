from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.auth import LoginResponse
from app.schemas.setup import FirstAdminSetupRequest
from app.services import setup_service

router = APIRouter(prefix="/api/v1/setup", tags=["v1-setup"])


@router.get("/status")
def setup_status(db: Session = Depends(get_db)) -> dict:
    """Public: whether the sole administrator account exists yet."""
    return setup_service.setup_status(db)


@router.post("/admin", response_model=LoginResponse)
def create_first_admin(
    payload: FirstAdminSetupRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> LoginResponse:
    client_ip = request.client.host if request.client else None
    return setup_service.create_first_admin(
        db,
        username=payload.username,
        full_name=payload.full_name,
        password=payload.password,
        licence_public_key=payload.licence_public_key,
        client_ip=client_ip,
    )
