import threading

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.security.auth import require_roles

router = APIRouter(prefix="/api/v1/admin", tags=["v1-admin-ops"])


@router.post("/restart")
def restart_server(
    request: Request,
    _current_user=Depends(require_roles("admin")),
) -> dict:
    """Restart the faculty server from the portal (administrator only).

    On an installed faculty PC the launcher supervises Uvicorn: this sets
    its ``should_exit`` flag, Uvicorn shuts down cleanly, and the supervisor
    immediately starts it again (the dashboard reconnects automatically).
    In plain dev runs without the supervisor there is nothing to signal.
    """
    server = getattr(request.app.state, "uvicorn_server", None)
    if server is None:
        return {
            "restart_scheduled": False,
            "message": (
                "This server was not started by the KARE ULM supervisor, so portal restart is not available. "
                "On the installed faculty PC, use the KARE ULM Faculty Server shortcut to start it (it then supervises and auto-restarts)."
            ),
        }
    timer = threading.Timer(0.6, lambda: setattr(server, "should_exit", True))
    timer.daemon = True
    timer.start()
    return {
        "restart_scheduled": True,
        "message": "Faculty server is restarting. This page will reconnect automatically in a few seconds.",
    }


@router.post("/apply-restore")
def apply_staged_restore(
    request: Request,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> dict:
    """Apply the staged .restore-pending database at the next (re)start.

    The file swap itself happens in the launcher before serving, while
    no server process holds the database open; the current database is
    kept as a .pre-restore-<timestamp> copy. This endpoint validates
    the staged file, audits the request, and triggers a supervised
    restart when one is attached.
    """
    from app.core.config import settings
    from app.models.system import AuditLog
    from app.services.backup_service import _resolve_sqlite_path, validate_sqlite_file

    live = _resolve_sqlite_path(settings.database_url)
    pending = live.with_name(live.name + ".restore-pending")
    if not pending.exists():
        raise HTTPException(status_code=404, detail="No staged restore found. Stage a backup restore first (Prepare restore).")
    validate_sqlite_file(pending)

    db.add(
        AuditLog(
            actor_id=current_user.user_id,
            action="restore_apply_requested",
            entity_type="backup_record",
            entity_id=None,
            details=f"pending={pending}",
        )
    )
    db.commit()

    server = getattr(request.app.state, "uvicorn_server", None)
    if server is not None:
        timer = threading.Timer(0.6, lambda: setattr(server, "should_exit", True))
        timer.daemon = True
        timer.start()
        return {
            "applied_on_restart": True,
            "supervised": True,
            "message": "Staged restore will be applied as the server restarts. This page will reconnect automatically; sign in again afterwards.",
            "restore_path": str(pending),
        }
    return {
        "applied_on_restart": True,
        "supervised": False,
        "message": "Staged restore validated. Start the faculty server again (desktop shortcut); the restore is applied before it serves requests, keeping a .pre-restore copy of the current database.",
        "restore_path": str(pending),
    }
