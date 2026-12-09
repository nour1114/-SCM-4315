# Service B explanation

## Why this service exists
Service B is the single owner of compute capacity. Service A must never edit capacity directly;
it asks this service through gRPC.

## CreditManager
`CreditManager` contains the business logic and in-memory state:
- `_capacities`: configured capacity for each resource.
- `_reservations`: active reservations, keyed by allocation ID.
- `_released`: allocation IDs that were released, used to reject duplicate releases.
- `RLock`: prevents concurrent requests from interleaving capacity mutations.

## Operations
- `get_availability`: returns capacity, reserved credits and available credits.
- `reserve`: validates and reserves credits only if enough are available.
- `adjust`: changes an existing reservation. It checks additional capacity before changing state.
- `release`: removes an active reservation once and restores its credits.

## gRPC server
`server.py` implements the four RPC methods defined in the `.proto` contract. It translates
business-rule failures into gRPC status errors. The service listens on port 50051 for local
development; it is an internal service and must not be exposed publicly.

## Important limitation at this stage
The assignment permits in-memory storage and one replica per service. Reservations are therefore
lost when Service B restarts. Persistence is not required by the assignment, but the README and
demonstration should make this behavior clear.
