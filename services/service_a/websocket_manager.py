
from collections import defaultdict

from fastapi import WebSocket


class WebSocketManager:
    def __init__(self):
        self.connections: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, websocket: WebSocket):
        await websocket.accept()

    def subscribe(self, resource_id: str, websocket: WebSocket):
        self.connections[resource_id].add(websocket)

    def disconnect(self, resource_id: str, websocket: WebSocket):
        connections = self.connections.get(resource_id)

        if connections:
            connections.discard(websocket)

            if not connections:
                self.connections.pop(resource_id, None)

    async def send_to_resource(self, resource_id: str, event: dict):
        connections = list(self.connections.get(resource_id, set()))

        for websocket in connections:
            try:
                await websocket.send_json(event)
            except Exception:
                self.disconnect(resource_id, websocket)
