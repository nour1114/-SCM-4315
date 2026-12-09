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
- Provide a SOAP 1.1 availability endpoint and WSDL.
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

The system exposes:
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
- Docker
- Docker Compose
- Kubernetes
- PowerShell CI/CD automation

## Project Structure

```text
SCM-4315/
â”œâ”€â”€ clients/
â”œâ”€â”€ docs/
â”œâ”€â”€ k8s/
â”œâ”€â”€ logs/
â”œâ”€â”€ proto/
â”œâ”€â”€ services/
â”‚   â”œâ”€â”€ service_a/
â”‚   â””â”€â”€ service_b/
â”œâ”€â”€ tests/
â”œâ”€â”€ Dockerfile.service_a
â”œâ”€â”€ Dockerfile.service_b
â”œâ”€â”€ docker-compose.yml
â”œâ”€â”€ deploy.ps1
â”œâ”€â”€ requirements.txt
â”œâ”€â”€ assignment-config.json
â””â”€â”€ README.md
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

## Running the Services Locally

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

## Docker Deployment

Dockerfiles are provided separately for both services.

Build and run the services using Docker Compose:

```powershell
$env:JWT_SECRET = python -c "import secrets; print(secrets.token_urlsafe(48))"
docker compose up --build
```

The services communicate through the Docker Compose network.

To stop the containers:

```powershell
docker compose down
```

## Kubernetes Deployment

The Kubernetes manifests are located in the `k8s/` directory.

The deployment uses:
- Namespace: `scm-4315`
- Service A Deployment and ClusterIP Service
- Service B Deployment and ClusterIP Service
- Kubernetes Secret for the JWT signing key

Create the namespace:

```powershell
kubectl apply -f k8s/namespace.yaml
```

Create the JWT secret:

```powershell
$env:JWT_SECRET = python -c "import secrets; print(secrets.token_urlsafe(48))"

kubectl create secret generic scm-4315-secrets `
  --from-literal=JWT_SECRET="$env:JWT_SECRET" `
  -n scm-4315
```

Apply the Kubernetes resources:

```powershell
kubectl apply -f k8s/service-b-service.yaml
kubectl apply -f k8s/service-b-deployment.yaml
kubectl apply -f k8s/service-a-service.yaml
kubectl apply -f k8s/service-a-deployment.yaml
```

Check deployment status:

```powershell
kubectl get pods -n scm-4315
kubectl get services -n scm-4315
```

Access Service A locally using port forwarding:

```powershell
kubectl port-forward service/service-a 8000:8000 -n scm-4315
```

Then open:

```text
http://127.0.0.1:8000
```

## CI/CD Automation

A PowerShell deployment script is provided:

```text
deploy.ps1
```

Run the pipeline from the project root:

```powershell
.\deploy.ps1
```

The script automatically:

1. Runs the pytest test suite.
2. Builds versioned Docker images for Service A and Service B.
3. Checks Kubernetes cluster availability.
4. Verifies that the required Kubernetes Secret exists.
5. Applies Kubernetes manifests.
6. Updates both Kubernetes Deployments with the newly built images.
7. Waits for successful Kubernetes rollouts.
8. Displays the final Pod status.
9. Saves an execution log under `logs/`.

The pipeline stops if a command fails.

### Successful Pipeline Execution

Verified execution:

- Automated tests: 33 passed.
- Service B Docker image: built successfully.
- Service A Docker image: built successfully.
- Kubernetes manifests: applied successfully.
- Service B rollout: successful.
- Service A rollout: successful.
- Final Pods: both Running, 1/1 Ready.

Verified image version:

```text
20261210-002101
```

Execution log:

```text
logs/cicd-successful-run.txt
```

## Testing

Run the complete automated test suite:

```powershell
python -m pytest -v
```

The automated tests cover:

- JWT token validation and expiration.
- REST authentication and authorization.
- Role-based access restrictions.
- Resource and allocation validation.
- Credit reservation and adjustment.
- Insufficient capacity handling.
- Duplicate release prevention.
- Failed operations leaving state unchanged.
- Service error handling.
- WebSocket authentication and subscriptions.

REST, SOAP, gRPC, and WebSocket integration scenarios have also been tested manually.

## Implementation Status

- [x] Assignment configuration
- [x] Service B resource and credit management
- [x] gRPC server and client
- [x] REST API allocation operations
- [x] JWT authentication and role-based authorization
- [x] SOAP 1.1 endpoint and WSDL
- [x] WebSocket subscriptions and transaction notifications
- [x] Automated tests
- [x] Dockerfiles and Docker Compose deployment
- [x] Kubernetes Deployments and Services
- [x] Kubernetes Secret configuration
- [x] PowerShell CI/CD automation
- [x] Successful automated pipeline execution
- [ ] Final integration review and submission evidence

## Security Notes

- JWT secrets are provided through environment variables or Kubernetes Secrets.
- Never commit real credentials or secrets.
- Demo credentials are intended only for local assignment testing.
- The demo credentials should be replaced with a proper credential-management mechanism in a production environment.
