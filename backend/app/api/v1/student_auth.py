from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.student_auth import (
    StudentChangePasswordRequest,
    StudentLoginRequest,
    StudentLoginResponse,
    StudentMeOut,
)
from app.security.auth import get_current_user
from app.services import student_auth_service

router = APIRouter(prefix="/api/v1/student-auth", tags=["v1-student-auth"])


@router.post("/login", response_model=StudentLoginResponse)
def student_login(
    payload: StudentLoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    client_ip = request.client.host if request.client else None
    return student_auth_service.login_student(
        db,
        register_no=payload.register_no,
        password=payload.password,
        device_id=payload.device_id,
        client_ip=client_ip,
    )


@router.post("/change-password", response_model=StudentLoginResponse)
def change_password(
    payload: StudentChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    return student_auth_service.change_student_password(
        db,
        user=current_user,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )


@router.get("/me", response_model=StudentMeOut)
def student_me(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict:
    return student_auth_service.student_me(db, user=current_user)
