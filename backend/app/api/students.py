from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.student import StudentDetailOut, StudentImportResponse, StudentUpdate, StudentsListResponse
from app.security.auth import require_roles
from app.services import student_service

router = APIRouter(prefix="/api/students", tags=["students"])


@router.get("", response_model=StudentsListResponse)
def list_students(
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> StudentsListResponse:
    return StudentsListResponse(items=student_service.list_students(db))


@router.get("/{student_id}", response_model=StudentDetailOut)
def get_student(
    student_id: int,
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> StudentDetailOut:
    return student_service.get_student(db, student_id)


@router.patch("/{student_id}", response_model=StudentDetailOut)
def update_student(
    student_id: int,
    payload: StudentUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "faculty")),
) -> StudentDetailOut:
    student_service.update_student(db, student_id, payload, actor_id=current_user.user_id)
    return student_service.get_student(db, student_id)


@router.post("/import", response_model=StudentImportResponse)
def import_students(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "faculty")),
) -> StudentImportResponse:
    return student_service.import_students(db, file, actor_id=current_user.user_id)
