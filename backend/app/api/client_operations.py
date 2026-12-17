from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.operations import (
    ClientAttendanceRequest,
    ClientAttendanceResponse,
    ClientExamAttendanceRequest,
    ClientExamResponse,
    ClientMeSessionResponse,
)
from app.security.auth import authenticate_token, get_role_name
from app.services import client_operations_service, student_auth_service

router = APIRouter(prefix="/api/client", tags=["student-client"])


def _student_id_from_token(request: Request, db: Session) -> int | None:
    """When a student is signed in, attendance/session belongs to that
    student — never guessed from the device. No token = device fallback."""
    header = request.headers.get("authorization") or ""
    if not header.lower().startswith("bearer "):
        return None
    token = header.split(" ", 1)[1].strip()
    if not token:
        return None
    user = authenticate_token(db, token)  # invalid/expired token -> 401
    if get_role_name(db, user.role_id) != "student":
        return None
    student = student_auth_service.find_student(db, user.username)
    return student.id if student else None


@router.get("/me/session", response_model=ClientMeSessionResponse)
def get_my_session(
    request: Request,
    device_id: str = Query(min_length=8, max_length=128),
    db: Session = Depends(get_db),
) -> ClientMeSessionResponse:
    student_id = _student_id_from_token(request, db)
    return client_operations_service.get_me_session(db, device_id=device_id, student_id=student_id)


@router.post("/attendance", response_model=ClientAttendanceResponse)
def mark_client_attendance(
    payload: ClientAttendanceRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> ClientAttendanceResponse:
    student_id = _student_id_from_token(request, db)
    return client_operations_service.mark_client_attendance(
        db,
        device_id=payload.device_id,
        session_id=payload.session_id,
        status=payload.status,
        student_id=student_id,
    )


@router.get("/me/exam", response_model=ClientExamResponse)
def get_my_exam(
    request: Request,
    device_id: str = Query(min_length=8, max_length=128),
    db: Session = Depends(get_db),
) -> ClientExamResponse:
    student_id = _student_id_from_token(request, db)
    return client_operations_service.get_current_exam(db, device_id=device_id, student_id=student_id)


@router.post("/exams/attendance", response_model=ClientAttendanceResponse)
def mark_client_exam_attendance(
    payload: ClientExamAttendanceRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> ClientAttendanceResponse:
    student_id = _student_id_from_token(request, db)
    return client_operations_service.mark_client_exam_attendance(
        db,
        device_id=payload.device_id,
        exam_session_id=payload.exam_session_id,
        status=payload.status,
        student_id=student_id,
    )
