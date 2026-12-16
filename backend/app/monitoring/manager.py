"""Live lab status WebSocket broadcast manager.

Clients connect to ``/ws/lab-status`` with an admin/faculty bearer token in the
``token`` query parameter. Heartbeat handlers call ``notify_device_update`` after
recording a heartbeat so dashboards refresh live.
"""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket

from app.core.time import format_ist_iso


class LabStatusManager:
    def __init__(self) -> None:
        self._connections: list[WebSocket] = []
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.append(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            if websocket in self._connections:
                self._connections.remove(websocket)

    async def broadcast(self, payload: dict[str, Any]) -> None:
        message = json.dumps(payload, default=str)
        async with self._lock:
            connections = list(self._connections)
        stale: list[WebSocket] = []
        for ws in connections:
            try:
                await ws.send_text(message)
            except Exception:
                stale.append(ws)
        for ws in stale:
            await self.disconnect(ws)

    async def broadcast_device_update(self, device_id: str, status: str, **extra: Any) -> None:
        await self.broadcast(
            {
                "type": "device_update",
                "device_id": device_id,
                "status": status,
                "timestamp": format_ist_iso(datetime.now(timezone.utc)),
                **extra,
            }
        )


manager = LabStatusManager()


async def notify_device_update(device_id: str, status: str, **extra: Any) -> None:
    """Broadcast a device heartbeat/status change to connected dashboards."""
    await manager.broadcast_device_update(device_id=device_id, status=status, **extra)
