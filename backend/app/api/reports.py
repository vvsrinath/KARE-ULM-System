from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.security.auth import require_roles
from app.services import report_service

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/attendance.csv")
def attendance_csv(
    session_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> Response:
    content = report_service.attendance_csv(db, session_id=session_id)
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="kare-ulm-attendance.csv"'},
    )


@router.get("/attendance.pdf")
def attendance_pdf(
    session_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> Response:
    content = report_service.attendance_pdf(db, session_id=session_id)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="kare-ulm-attendance.pdf"'},
    )


@router.get("/devices.xlsx")
def devices_xlsx(
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> Response:
    content = report_service.devices_xlsx(db)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="kare-ulm-devices.xlsx"'},
    )
