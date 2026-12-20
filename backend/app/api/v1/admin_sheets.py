from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.security.auth import require_roles
from app.services import admin_sheets_service

router = APIRouter(prefix="/api/v1/admin/sheets", tags=["v1-admin-sheets"])

_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _download(content: bytes, filename: str) -> Response:
    return Response(
        content=content,
        media_type=_XLSX,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/template.xlsx")
def combined_template(_current_user=Depends(require_roles("admin"))):
    return _download(admin_sheets_service.combined_template(), "kare-ulm-faculty-students-sheet.xlsx")


@router.get("/faculty-template.xlsx")
def faculty_template(_current_user=Depends(require_roles("admin"))):
    return _download(admin_sheets_service.faculty_template(), "kare-ulm-faculty-sheet.xlsx")


@router.get("/students-template.xlsx")
def students_template(_current_user=Depends(require_roles("admin"))):
    return _download(admin_sheets_service.students_template(), "kare-ulm-students-sheet.xlsx")


@router.post("/upload")
async def upload_sheet(
    file: UploadFile = File(...),
    deactivate_missing: bool = Form(default=True),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> dict:
    """One-click upload: the latest sheet updates faculty and students."""
    return await admin_sheets_service.upload_workbook(
        db,
        file,
        actor_id=current_user.user_id,
        deactivate_missing=deactivate_missing,
    )


@router.get("/computers-template.xlsx")
def computers_template(_current_user=Depends(require_roles("admin"))):
    return _download(admin_sheets_service.computers_template(), "kare-ulm-computers-sheet.xlsx")


@router.post("/computers")
async def upload_computers(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> dict:
    """Bulk computer import (manual/IP/MAC sheet, also via combined upload)."""
    return await admin_sheets_service.upload_computers(
        db, file, actor_id=current_user.user_id
    )
