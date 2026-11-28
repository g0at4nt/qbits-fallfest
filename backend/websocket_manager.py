"""
WebSocket Connection Manager.
Dispatches real-time telemetry, channel state changes, and chat events to connected clients.
"""

from typing import List, Dict, Any
from fastapi import WebSocket
import json
import logging

logger = logging.getLogger("websocket_manager")


class WebSocketManager:
    """Manages WebSocket connections and broadcasts events to all active clients."""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket client connected. Active connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"WebSocket client disconnected. Active connections: {len(self.active_connections)}")

    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast JSON message to all connected clients."""
        dead_connections = []
        try:
            payload = json.dumps(message, default=str)
        except Exception as e:
            logger.error(f"Failed to serialize broadcast payload: {e}")
            return

        for connection in list(self.active_connections):
            try:
                await connection.send_text(payload)
            except Exception as e:
                logger.warning(f"Error broadcasting to client: {e}")
                dead_connections.append(connection)

        for dead in dead_connections:
            self.disconnect(dead)

    async def broadcast_event(self, event_type: str, data: Dict[str, Any]):
        """Helper to send standardized typed events."""
        await self.broadcast({
            "type": event_type,
            "data": data,
        })
