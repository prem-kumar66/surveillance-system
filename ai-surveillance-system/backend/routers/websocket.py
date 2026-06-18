"""
WebSocket router: pushes real-time alerts to connected dashboard clients.
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import asyncio
import json

router = APIRouter()


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []
        self.loop = None  # set on first connection (event loop reference)

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        if self.loop is None:
            self.loop = asyncio.get_event_loop()

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def _broadcast(self, message: dict):
        data = json.dumps(message)
        stale = []
        for connection in self.active_connections:
            try:
                await connection.send_text(data)
            except Exception:
                stale.append(connection)
        for s in stale:
            self.disconnect(s)

    def broadcast_sync(self, message: dict):
        """
        Thread-safe broadcast callable for use from the pipeline's
        background thread. Schedules the async broadcast on the
        main event loop.
        """
        if self.loop is None:
            return  # no clients have ever connected
        asyncio.run_coroutine_threadsafe(self._broadcast(message), self.loop)


manager = ConnectionManager()


@router.websocket("/ws/alerts")
async def websocket_alerts(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive; client doesn't need to send anything
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket) 
