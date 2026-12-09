
# SCM-4315 | Cloud Allocation / Compute Credits

Individual Software Configuration Management assignment.

## Assignment Configuration

- Student ID: `2124314`
- Assignment Number: `4315`
- Project: Cloud Allocation / Compute Credits
- Service A: Allocation Service
- Service B: Compute Credits Service
- Kubernetes Namespace: `scm-4315`

## Business Rules

- Standard instance costs 1 compute credit.
- Premium instance costs 2 compute credits.
- Maximum 2 instances per allocation.
- An allocation succeeds only after Service B confirms the reservation.
- Updating an allocation adjusts its reserved credits.
- Cancelling an allocation releases its reserved credits.
- A reservation cannot be released more than once.
- Failed operations must not modify resource availability.

## Initial Resources

| Resource ID | Initial Capacity |
|---|---:|
| 4315-R1 | 4335 |
| 4315-R2 | 4340 |
| 4315-R3 | 4345 |

## Architecture

The system consists of two independently runnable services.

### Service A: Allocation Service

Built with FastAPI.

Responsibilities:
- Manage allocation transactions.
- Expose REST API endpoints.
- Provide SOAP 1.1 availability endpoint and WSDL.
- Manage WebSocket subscriptions and notifications.
- Authenticate users using JWT.
- Communicate with Service B through gRPC.

### Service B: Compute Credits Service

Built with Python gRPC and Protocol Buffers.

Responsibilities:
- Manage resource capacities.
- Reserve compute credits.
- Adjust existing reservations.
- Release reservations.
- Reject invalid operations and insufficient capacity.

### Communication

Service A communicates with Service B using gRPC for availability checks and capacity changes.

The system also exposes:
- REST API
- SOAP 1.1
- WebSocket
- gRPC

## Authentication and Authorization

JWT authentication protects REST endpoints and WebSocket connections.

- Tokens are signed using HS256.
- Tokens include expiration, issuer, and audience claims.
- Regular users can access protected read operations.
- Admin users are required for update and delete operations.

Demo credentials:

| Username | Password | Role |
|---|---|---|
| admin | admin123 | Admin |
| user | user123 | User |

These credentials are for assignment demonstration only.

## Technologies

- Python
- FastAPI
- gRPC
- Protocol Buffers
- SOAP 1.1
- WebSockets
- JWT
- pytest
- Docker (planned)
- Kubernetes (planned)
- CI/CD automation (planned)

## Project Structure

```text
SCM-4315/
├── clients/
├── docs/
├── proto/
├── services/
│   ├── service_a/
│   └── service_b/
├── tests/
├── assignment-config.json
├── requirements.txt
└── README.md
```

## Setup

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Generate a runtime JWT secret:

```powershell
$env:JWT_SECRET = python -c "import secrets; print(secrets.token_urlsafe(48))"
```

The JWT secret must be configured in the terminal running Service A and in any terminal running tests that import the authentication module.

Never commit the actual secret.

## Running the Services

### 1. Start Service B

In the first terminal:

```powershell
python -m services.service_b.server
```

Service B listens on port `50051`.

### 2. Start Service A

In a second terminal:

```powershell
$env:JWT_SECRET = "YOUR_SECRET_VALUE"
uvicorn services.service_a.main:app --reload --port 8000
```

Service A is available at:

```text
http://127.0.0.1:8000
```

Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

SOAP WSDL:

```text
http://127.0.0.1:8000/soap
```

WebSocket endpoint:

```text
ws://127.0.0.1:8000/ws
```

## Testing

Run the complete automated test suite:

```powershell
python -m pytest -v
```

The tests cover authentication, authorization, validation, business rules, Service B logic, gRPC-related behavior, and WebSocket behavior.

REST, SOAP, gRPC, and WebSocket integration scenarios have also been tested manually.

## Implementation Status

- [x] Assignment configuration
- [x] Service B resource and credit management
- [x] gRPC server and client
- [x] REST API allocation operations
- [x] JWT authentication and role-based authorization
- [x] SOAP 1.1 endpoint and WSDL
- [x] WebSocket subscriptions and transaction notifications
- [x] Automated tests for implemented functionality
- [ ] Dockerfiles and container deployment
- [ ] Kubernetes deployment and services
- [ ] CI/CD automation
- [ ] Final integration testing and documentation

## Security Notes

- JWT secrets are provided through environment variables.
- Do not commit real credentials or secrets.
- Demo credentials are intended only for local assignment testing.
