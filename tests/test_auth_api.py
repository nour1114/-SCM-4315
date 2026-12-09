
import pytest
from fastapi.testclient import TestClient

from services.service_a.main import app, allocations
from services.service_a import main


@pytest.fixture
def client():
    allocations.clear()
    with TestClient(app) as test_client:
        yield test_client
    allocations.clear()


def get_token(client, username, password):
    response = client.post(
        "/token",
        data={
            "username": username,
            "password": password,
        },
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_allocations_reject_request_without_token(client):
    response = client.get("/allocations")

    assert response.status_code == 401


def test_allocations_reject_invalid_token(client):
    response = client.get(
        "/allocations",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


def test_user_can_access_protected_get(client):
    token = get_token(client, "user", "user123")

    response = client.get(
        "/allocations",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200


def test_user_cannot_update_allocation(client):
    token = get_token(client, "user", "user123")

    response = client.put(
        "/allocations/nonexistent-id",
        json={
            "resource_id": "4315-R1",
            "instance_type": "standard",
            "instance_count": 1,
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_user_cannot_delete_allocation(client):
    token = get_token(client, "user", "user123")

    response = client.delete(
        "/allocations/nonexistent-id",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_admin_can_reach_update_endpoint(client):
    token = get_token(client, "admin", "admin123")

    response = client.put(
        "/allocations/nonexistent-id",
        json={
            "resource_id": "4315-R1",
            "instance_type": "standard",
            "instance_count": 1,
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    # 404 proves the request passed the admin authorization check.
    assert response.status_code == 404


def test_admin_can_reach_delete_endpoint(client):
    token = get_token(client, "admin", "admin123")

    response = client.delete(
        "/allocations/nonexistent-id",
        headers={"Authorization": f"Bearer {token}"},
    )

    # 404 proves the request passed the admin authorization check.
    assert response.status_code == 404

def test_grpc_failure_does_not_create_allocation(client, monkeypatch):
    from services.service_a.grpc_client import CreditServiceError

    def fail_reservation(*args, **kwargs):
        raise CreditServiceError(
            "UNAVAILABLE",
            "gRPC service is unavailable",
        )

    monkeypatch.setattr(
        main.credit_client,
        "reserve_credits",
        fail_reservation,
    )

    token = get_token(client, "user", "user123")

    response = client.post(
        "/allocations",
        json={
            "resource_id": "4315-R1",
            "instance_type": "standard",
            "instance_count": 1,
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 503
    assert len(allocations) == 0
