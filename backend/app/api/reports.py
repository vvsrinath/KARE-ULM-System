from datetime import date

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.security.auth import require_roles
from app.services import analytics_service, report_service

router = APIRouter(prefix="/api/reports", tags=["reports"])

_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _response(content: bytes, media_type: str, filename: str) -> Response:
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/attendance.csv")
def attendance_csv(
    session_id: int | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    class_section_id: int | None = Query(default=None),
    subject_id: int | None = Query(default=None),
    register_no: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> Response:
    content = report_service.attendance_csv(
        db,
        session_id=session_id,
        date_from=date_from,
        date_to=date_to,
        class_section_id=class_section_id,
        subject_id=subject_id,
        register_no=register_no,
    )
    return _response(content, "text/csv; charset=utf-8", "kare-ulm-attendance.csv")


@router.get("/attendance.pdf")
def attendance_pdf(
    session_id: int | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    class_section_id: int | None = Query(default=None),
    subject_id: int | None = Query(default=None),
    register_no: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> Response:
    content = report_service.attendance_pdf(
        db,
        session_id=session_id,
        date_from=date_from,
        date_to=date_to,
        class_section_id=class_section_id,
        subject_id=subject_id,
        register_no=register_no,
    )
    return _response(content, "application/pdf", "kare-ulm-attendance.pdf")


@router.get("/attendance.xlsx")
def attendance_xlsx(
    session_id: int | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    class_section_id: int | None = Query(default=None),
    subject_id: int | None = Query(default=None),
    register_no: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> Response:
    content = report_service.attendance_xlsx(
        db,
        session_id=session_id,
        date_from=date_from,
        date_to=date_to,
        class_section_id=class_section_id,
        subject_id=subject_id,
        register_no=register_no,
    )
    return _response(content, _XLSX, "kare-ulm-attendance.xlsx")


@router.get("/students.xlsx")
def students_xlsx(
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> Response:
    return _response(report_service.students_xlsx(db), _XLSX, "kare-ulm-students.xlsx")


@router.get("/student.pdf")
def student_pdf(
    register_no: str = Query(min_length=1),
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> Response:
    content = report_service.student_pdf(db, register_no)
    return _response(content, "application/pdf", f"kare-ulm-student-{register_no}.pdf")


@router.get("/analytics/attendance")
def attendance_analytics(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    class_section_id: int | None = Query(default=None),
    subject_id: int | None = Query(default=None),
    session_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> dict:
    return analytics_service.attendance_analytics(
        db,
        date_from=date_from,
        date_to=date_to,
        class_section_id=class_section_id,
        subject_id=subject_id,
        session_id=session_id,
    )


@router.get("/devices.xlsx")
def devices_xlsx(
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> Response:
    content = report_service.devices_xlsx(db)
    return _response(content, _XLSX, "kare-ulm-devices.xlsx")
