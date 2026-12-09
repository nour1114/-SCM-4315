
import asyncio
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from services.service_a.main import app, allocations
from services.service_a import main
from services.service_a.websocket_manager import WebSocketManager


@pytest.fixture
def client():
    allocations.clear()
    main.websocket_manager.connections.clear()

    with TestClient(app) as test_client:
        yield test_client

    allocations.clear()
    main.websocket_manager.connections.clear()


def get_token(client, username="user", password="user123"):
    response = client.post(
        "/token",
        data={
            "username": username,
            "password": password,
        },
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def fake_availability(resource_id):
    return SimpleNamespace(
        resource_id=resource_id,
        capacity=4335,
        reserved=0,
        available=4335,
    )


def test_websocket_rejects_missing_token(client):
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect("/ws"):
            pass

    assert error.value.code == 1008


def test_websocket_rejects_invalid_token(client):
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect("/ws?token=invalid-token"):
            pass

    assert error.value.code == 1008


def test_websocket_accepts_valid_token_and_subscribes(client, monkeypatch):
    token = get_token(client)

    monkeypatch.setattr(
        main.credit_client,
        "get_availability",
        fake_availability,
    )

    with client.websocket_connect(f"/ws?token={token}") as websocket:
        websocket.send_json({
            "action": "subscribe",
            "resource_id": "4315-R1",
        })

        response = websocket.receive_json()

        assert response == {
            "type": "subscribed",
            "resource_id": "4315-R1",
        }

        assert len(
            main.websocket_manager.connections["4315-R1"]
        ) == 1


def test_websocket_rejects_unsupported_action(client):
    token = get_token(client)

    with client.websocket_connect(f"/ws?token={token}") as websocket:
        websocket.send_json({
            "action": "unsubscribe",
            "resource_id": "4315-R1",
        })

        response = websocket.receive_json()

        assert response["type"] == "error"
        assert response["message"] == "Unsupported action."


def test_websocket_rejects_invalid_resource_id(client):
    token = get_token(client)

    with client.websocket_connect(f"/ws?token={token}") as websocket:
        websocket.send_json({
            "action": "subscribe",
            "resource_id": "4315-R9",
        })

        response = websocket.receive_json()

        assert response["type"] == "error"
        assert response["message"] == "Invalid resource ID."


def test_websocket_manager_sends_event_and_disconnects():
    class FakeWebSocket:
        def __init__(self):
            self.events = []

        async def send_json(self, event):
            self.events.append(event)

    async def run_test():
        manager = WebSocketManager()
        websocket = FakeWebSocket()

        manager.subscribe("4315-R1", websocket)

        event = {
            "transaction_id": "test-123",
            "resource_id": "4315-R1",
            "event_type": "created",
            "remaining_capacity": 4331,
        }

        await manager.send_to_resource("4315-R1", event)

        assert websocket.events == [event]

        manager.disconnect("4315-R1", websocket)

        assert "4315-R1" not in manager.connections

    asyncio.run(run_test())
