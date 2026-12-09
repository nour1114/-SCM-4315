"""In-memory compute-credit reservation logic for SCM-4315."""
from dataclasses import dataclass
from threading import RLock


INITIAL_RESOURCES = {
    "4315-R1": 4335,
    "4315-R2": 4340,
    "4315-R3": 4345,
}


@dataclass(frozen=True)
class Reservation:
    allocation_id: str
    resource_id: str
    credits: int


class CreditManager:
    """Owns capacities and reservations. All mutations are thread-safe."""

    def __init__(self, capacities: dict[str, int] | None = None):
        self._capacities = dict(capacities or INITIAL_RESOURCES)
        if any(not isinstance(v, int) or v < 0 for v in self._capacities.values()):
            raise ValueError("Capacities must be non-negative integers.")
        self._reservations: dict[str, Reservation] = {}
        self._released: set[str] = set()
        self._lock = RLock()

    def _validate_resource(self, resource_id: str) -> None:
        if resource_id not in self._capacities:
            raise ValueError(f"Unknown resource ID: {resource_id}")

    def get_availability(self, resource_id: str) -> dict:
        with self._lock:
            self._validate_resource(resource_id)
            reserved = sum(
                item.credits for item in self._reservations.values()
                if item.resource_id == resource_id
            )
            capacity = self._capacities[resource_id]
            return {
                "resource_id": resource_id,
                "capacity": capacity,
                "reserved": reserved,
                "available": capacity - reserved,
            }

    def reserve(self, allocation_id: str, resource_id: str, credits: int) -> dict:
        with self._lock:
            self._validate_resource(resource_id)
            if not allocation_id.strip():
                raise ValueError("allocation_id is required.")
            if not isinstance(credits, int) or credits <= 0:
                raise ValueError("credits must be a positive integer.")
            if allocation_id in self._reservations or allocation_id in self._released:
                raise ValueError("Allocation ID has already been used.")
            available = self.get_availability(resource_id)["available"]
            if credits > available:
                raise ValueError("Insufficient compute credits.")
            self._reservations[allocation_id] = Reservation(allocation_id, resource_id, credits)
            return {"success": True, "message": "Credits reserved.", 
                    "available": available - credits}

    def adjust(self, allocation_id: str, resource_id: str, new_credits: int) -> dict:
        with self._lock:
            self._validate_resource(resource_id)
            if not isinstance(new_credits, int) or new_credits <= 0:
                raise ValueError("new_credits must be a positive integer.")
            current = self._reservations.get(allocation_id)
            if current is None:
                raise ValueError("Active reservation not found.")
            if current.resource_id != resource_id:
                raise ValueError("Resource ID does not match the reservation.")
            current_available = self.get_availability(resource_id)["available"]
            additional = new_credits - current.credits
            if additional > current_available:
                raise ValueError("Insufficient compute credits for adjustment.")
            self._reservations[allocation_id] = Reservation(
                allocation_id, resource_id, new_credits
            )
            return {"success": True, "message": "Reservation adjusted.",
                    "available": current_available - additional}

    def release(self, allocation_id: str, resource_id: str) -> dict:
        with self._lock:
            self._validate_resource(resource_id)
            current = self._reservations.get(allocation_id)
            if current is None:
                if allocation_id in self._released:
                    raise ValueError("Reservation has already been released.")
                raise ValueError("Active reservation not found.")
            if current.resource_id != resource_id:
                raise ValueError("Resource ID does not match the reservation.")
            del self._reservations[allocation_id]
            self._released.add(allocation_id)
            available = self.get_availability(resource_id)["available"]
            return {"success": True, "message": "Credits released.", "available": available}
