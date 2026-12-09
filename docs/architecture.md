# Architecture

## Service ownership
- **Service A (Allocation):** owns allocation transaction records and exposes REST, SOAP 1.1,
  and WebSocket interfaces. REST and WebSocket are protected by JWT.
- **Service B (Compute Credits):** owns resource capacities and reservation state. It exposes
  an internal gRPC API only.

## Request flow
1. A client sends an allocation request to Service A.
2. Service A validates the requested resource and instance list.
3. Service A calculates credits: Standard = 1, Premium = 2.
4. Service A asks Service B over gRPC to reserve the calculated credits.
5. Service A creates the transaction only after Service B confirms success.
6. On update/cancellation, Service A coordinates the corresponding capacity adjustment/release.
7. Service A publishes WebSocket events to subscribers of the affected resource.

## Consistency rule
A rejected or failed capacity operation must not create or modify an allocation transaction.
Service B must reject insufficient capacity and duplicate releases without changing state.
