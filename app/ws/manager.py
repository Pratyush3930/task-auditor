import asyncio
import logging

from fastapi import WebSocket
from starlette.websockets import WebSocketDisconnect


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()
        self._lock = asyncio.Lock()
        self._logger = logging.getLogger(__name__)

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.add(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(websocket)

    async def broadcast(self, message: dict) -> None:
        async with self._lock:
            targets = list(self._connections)

        dead: list[WebSocket] = []
        for websocket in targets:
            try:
                await websocket.send_json(message)
            except (WebSocketDisconnect, RuntimeError, OSError):
                dead.append(websocket)
            except Exception:
                self._logger.exception("Unexpected websocket broadcast failure")

        if dead:
            async with self._lock:
                for websocket in dead:
                    self._connections.discard(websocket)

    async def close_all(self) -> None:
        async with self._lock:
            targets = list(self._connections)
            self._connections.clear()

        for websocket in targets:
            try:
                await websocket.close()
            except (WebSocketDisconnect, RuntimeError, OSError):
                continue
            except Exception:
                self._logger.exception("Unexpected websocket close failure")
