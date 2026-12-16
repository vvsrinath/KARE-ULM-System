from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect

from app.database.session import SessionLocal
from app.monitoring.manager import manager
from app.security.auth import authenticate_token

router = APIRouter(tags=["monitoring"])


@router.websocket("/ws/lab-status")
async def lab_status_socket(websocket: WebSocket, token: str = Query(default="")) -> None:
    try:
        with SessionLocal() as db:
            user = authenticate_token(db, token)
            role_name = getattr(user, "role_name", None)
            if role_name not in {"admin", "faculty"}:
                raise HTTPException(status_code=403, detail="Insufficient permissions")
    except HTTPException:
        await websocket.close(code=4401)
        return

    await manager.connect(websocket)
    try:
        await websocket.send_json(
            {
                "type": "connected",
                "message": "KARE ULM live lab status connected",
            }
        )
        while True:
            # The browser does not need to send anything; keep the socket alive
            # and let heartbeat/device events broadcast through the manager.
            await websocket.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect(websocket)
    except Exception:
        await manager.disconnect(websocket)
