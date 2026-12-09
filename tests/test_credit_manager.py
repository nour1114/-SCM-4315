import pytest
from services.service_b.credit_manager import CreditManager


@pytest.fixture
def manager():
    return CreditManager({"4315-R1": 10, "4315-R2": 15, "4315-R3": 20})


def test_initial_availability(manager):
    assert manager.get_availability("4315-R1") == {
        "resource_id": "4315-R1", "capacity": 10, "reserved": 0, "available": 10
    }


def test_reserve_reduces_available(manager):
    result = manager.reserve("alloc-1", "4315-R1", 3)
    assert result["available"] == 7
    assert manager.get_availability("4315-R1")["reserved"] == 3


def test_insufficient_capacity_leaves_state_unchanged(manager):
    with pytest.raises(ValueError, match="Insufficient"):
        manager.reserve("alloc-1", "4315-R1", 11)
    assert manager.get_availability("4315-R1")["available"] == 10


def test_duplicate_allocation_rejected(manager):
    manager.reserve("alloc-1", "4315-R1", 3)
    with pytest.raises(ValueError, match="already been used"):
        manager.reserve("alloc-1", "4315-R1", 2)
    assert manager.get_availability("4315-R1")["available"] == 7


def test_adjust_up_and_down(manager):
    manager.reserve("alloc-1", "4315-R1", 3)
    assert manager.adjust("alloc-1", "4315-R1", 5)["available"] == 5
    assert manager.adjust("alloc-1", "4315-R1", 2)["available"] == 8


def test_failed_adjustment_leaves_state_unchanged(manager):
    manager.reserve("alloc-1", "4315-R1", 8)
    with pytest.raises(ValueError, match="Insufficient"):
        manager.adjust("alloc-1", "4315-R1", 11)
    assert manager.get_availability("4315-R1")["available"] == 2


def test_release_restores_credits_and_duplicate_release_rejected(manager):
    manager.reserve("alloc-1", "4315-R1", 4)
    assert manager.release("alloc-1", "4315-R1")["available"] == 10
    with pytest.raises(ValueError, match="already been released"):
        manager.release("alloc-1", "4315-R1")
    assert manager.get_availability("4315-R1")["available"] == 10


def test_unknown_resource_rejected(manager):
    with pytest.raises(ValueError, match="Unknown resource"):
        manager.get_availability("wrong-id")
