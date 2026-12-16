from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.operations import (
    ClientAttendanceRequest,
    ClientAttendanceResponse,
    ClientMeSessionResponse,
)
from app.services import client_operations_service

router = APIRouter(prefix="/api/client", tags=["student-client"])


@router.get("/me/session", response_model=ClientMeSessionResponse)
def get_my_session(
    device_id: str = Query(min_length=8, max_length=128),
    db: Session = Depends(get_db),
) -> ClientMeSessionResponse:
    return client_operations_service.get_me_session(db, device_id=device_id)


@router.post("/attendance", response_model=ClientAttendanceResponse)
def mark_client_attendance(
    payload: ClientAttendanceRequest,
    db: Session = Depends(get_db),
) -> ClientAttendanceResponse:
    return client_operations_service.mark_client_attendance(
        db,
        device_id=payload.device_id,
        session_id=payload.session_id,
        status=payload.status,
    )
