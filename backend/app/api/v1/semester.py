from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.foundation import (
    SemesterArchiveOut,
    SemesterResetOut,
    SemesterResetRequest,
    SemesterStatusOut,
)
from app.security.auth import require_roles
from app.services import semester_service

router = APIRouter(prefix="/api/v1/semester", tags=["v1-semester"])


@router.get("/status", response_model=SemesterStatusOut)
def semester_status(db: Session = Depends(get_db)) -> SemesterStatusOut:
    """Public minimal status so student PCs and the login screen can show
    the expiry countdown / locked state without secrets."""
    status = semester_service.get_status(db)
    return SemesterStatusOut(
        cycle_id=status["cycle_id"],
        build_id=status["build_id"],
        product_version=status["product_version"],
        status=status["status"],
        locked=status["locked"],
        started_at=status["started_at"],
        expires_at=status["expires_at"],
        seconds_remaining=status["seconds_remaining"],
        days_remaining=status["days_remaining"],
        progress_percent=status["progress_percent"],
        archive_path=None,
        archived_at=status["archived_at"],
        licence_status=status.get("licence_status", "none"),
        licence_valid=status.get("licence_valid", False),
        licence_id=status.get("licence_id"),
        licence_expires_at=status.get("licence_expires_at"),
        licence_grace_days=status.get("licence_grace_days", 0),
        clock_rollback_detected=status.get("clock_rollback_detected", False),
    )


@router.get("", response_model=SemesterStatusOut)
def semester_detail(
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> SemesterStatusOut:
    status = semester_service.get_status(db)
    return SemesterStatusOut(**status)


@router.post("/archive", response_model=SemesterArchiveOut)
def archive_semester(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> SemesterArchiveOut:
    result = semester_service.archive_cycle(db, actor_id=current_user.user_id)
    return SemesterArchiveOut(
        cycle_id=result["cycle_id"],
        archive_path=result["archive_path"],
        files=result["files"],
        counts=result["counts"],
    )


@router.get("/archives")
def list_semester_archives(
    _current_user=Depends(require_roles("admin")),
) -> dict:
    return {"items": semester_service.list_archives()}


@router.post("/archive-and-reset", response_model=SemesterResetOut)
def archive_and_reset(
    payload: SemesterResetRequest | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> SemesterResetOut:
    started_at = semester_service.parse_datetime(payload.start_at) if payload else None
    result = semester_service.archive_and_start_new_cycle(
        db,
        actor_id=current_user.user_id,
        new_build_id=(payload.new_build_id if payload else None) or None,
        started_at=started_at,
    )
    return SemesterResetOut(
        previous_cycle_id=result["previous_cycle_id"],
        new_cycle_id=result["new_cycle_id"],
        archive_path=result["archive_path"],
        files=result["files"],
        counts=result["counts"],
        status=SemesterStatusOut(**result["status"]),
    )
