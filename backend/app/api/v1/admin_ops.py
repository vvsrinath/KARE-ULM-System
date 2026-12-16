import threading

from fastapi import APIRouter, Depends, Request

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
