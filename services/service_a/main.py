
import re
from uuid import uuid4

from fastapi import (
    FastAPI,
    HTTPException,
    status,
    Depends,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.security import OAuth2PasswordRequestForm

from services.service_a.schemas import (
    AllocationCreate,
    AllocationUpdate,
    AllocationResponse,
)

from services.service_a.grpc_client import (
    CreditServiceClient,
    CreditServiceError,
)

from services.service_a.auth import (
    create_access_token,
    verify_access_token,
)

from services.service_a.dependencies import (
    get_current_user,
    require_admin,
)

from services.service_a.soap import create_soap_router
from services.service_a.websocket_manager import WebSocketManager


app = FastAPI(
    title="SCM-4315 Allocation Service",
    description="REST API for managing compute resource allocations.",
    version="1.0.0",
)


allocations: dict[str, dict] = {}

credit_client = CreditServiceClient()

websocket_manager = WebSocketManager()

app.include_router(create_soap_router(credit_client))


users = {
    "admin": {
        "username": "admin",
        "password": "admin123",
        "role": "admin",
    },
    "user": {
        "username": "user",
        "password": "user123",
        "role": "user",
    },
}


def calculate_credits(instance_type, instance_count):
    cost_per_instance = {
        "standard": 1,
        "premium": 2,
    }

    return cost_per_instance[instance_type.value] * instance_count


def handle_grpc_error(error: CreditServiceError):
    if error.code == "NOT_FOUND":
        code = status.HTTP_404_NOT_FOUND
    elif error.code == "FAILED_PRECONDITION":
        code = status.HTTP_409_CONFLICT
    elif error.code == "UNAVAILABLE":
        code = status.HTTP_503_SERVICE_UNAVAILABLE
    else:
        code = status.HTTP_502_BAD_GATEWAY

    raise HTTPException(
        status_code=code,
        detail=f"Credit service error: {error.message}",
    )


async def notify_subscribers(
    resource_id: str,
    transaction_id: str,
    event_type: str,
):
    """Notify WebSocket subscribers after a successful transaction."""

    try:
        availability = credit_client.get_availability(resource_id)

        event = {
            "transaction_id": transaction_id,
            "resource_id": resource_id,
            "event_type": event_type,
            "remaining_capacity": availability.available,
        }

        await websocket_manager.send_to_resource(resource_id, event)

    except CreditServiceError:
        # The REST transaction has already succeeded.
        # A notification failure must not reverse that transaction.
        pass


# --------------------------------------------------
# ROOT
# --------------------------------------------------

@app.get("/")
def root():
    return {
        "service": "SCM-4315 Allocation Service",
        "status": "running",
    }


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

@app.post("/token")
def login(form_data: OAuth2PasswordRequestForm = Depends()):

    account = users.get(form_data.username)

    if account is None or account["password"] != form_data.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        username=account["username"],
        role=account["role"],
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


# --------------------------------------------------
# WEBSOCKET
# --------------------------------------------------

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):

    token = websocket.query_params.get("token")

    # Validate JWT before accepting the connection.
    if not token:
        await websocket.close(code=1008)
        return

    try:
        payload = verify_access_token(token)

        username = payload.get("sub")
        role = payload.get("role")

        if not username or role not in ("user", "admin"):
            await websocket.close(code=1008)
            return

    except Exception:
        await websocket.close(code=1008)
        return

    await websocket_manager.connect(websocket)

    subscribed_resources = set()

    try:
        while True:
            message = await websocket.receive_json()

            if not isinstance(message, dict):
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid message format.",
                })
                continue

            action = message.get("action")

            if action != "subscribe":
                await websocket.send_json({
                    "type": "error",
                    "message": "Unsupported action.",
                })
                continue

            resource_id = message.get("resource_id")

            if not isinstance(resource_id, str) or not re.fullmatch(
                r"4315-R[1-3]", resource_id
            ):
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid resource ID.",
                })
                continue

            # Confirm the resource exists in Service B.
            try:
                credit_client.get_availability(resource_id)

            except CreditServiceError as error:
                await websocket.send_json({
                    "type": "error",
                    "message": error.message,
                })
                continue

            websocket_manager.subscribe(resource_id, websocket)
            subscribed_resources.add(resource_id)

            await websocket.send_json({
                "type": "subscribed",
                "resource_id": resource_id,
            })

    except WebSocketDisconnect:
        pass

    finally:
        for resource_id in subscribed_resources:
            websocket_manager.disconnect(resource_id, websocket)


# --------------------------------------------------
# CREATE ALLOCATION
# --------------------------------------------------

@app.post(
    "/allocations",
    response_model=AllocationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_allocation(
    data: AllocationCreate,
    current_user: dict = Depends(get_current_user),
):

    allocation_id = str(uuid4())

    credits = calculate_credits(
        data.instance_type,
        data.instance_count,
    )

    try:
        credit_client.reserve_credits(
            allocation_id,
            data.resource_id,
            credits,
        )

    except CreditServiceError as error:
        handle_grpc_error(error)

    allocation = {
        "allocation_id": allocation_id,
        "resource_id": data.resource_id,
        "instance_type": data.instance_type,
        "instance_count": data.instance_count,
        "credits_reserved": credits,
        "status": "active",
    }

    allocations[allocation_id] = allocation

    await notify_subscribers(
        data.resource_id,
        allocation_id,
        "created",
    )

    return allocation


# --------------------------------------------------
# LIST ALLOCATIONS
# --------------------------------------------------

@app.get(
    "/allocations",
    response_model=list[AllocationResponse],
)
def list_allocations(
    current_user: dict = Depends(get_current_user),
):
    return list(allocations.values())


# --------------------------------------------------
# GET ONE ALLOCATION
# --------------------------------------------------

@app.get(
    "/allocations/{allocation_id}",
    response_model=AllocationResponse,
)
def get_allocation(
    allocation_id: str,
    current_user: dict = Depends(get_current_user),
):

    allocation = allocations.get(allocation_id)

    if allocation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Allocation not found.",
        )

    return allocation


# --------------------------------------------------
# UPDATE ALLOCATION
# --------------------------------------------------

@app.put(
    "/allocations/{allocation_id}",
    response_model=AllocationResponse,
)
async def update_allocation(
    allocation_id: str,
    data: AllocationUpdate,
    current_user: dict = Depends(require_admin),
):

    allocation = allocations.get(allocation_id)

    if allocation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Allocation not found.",
        )

    if data.resource_id != allocation["resource_id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Changing the resource ID is not supported.",
        )

    new_credits = calculate_credits(
        data.instance_type,
        data.instance_count,
    )

    try:
        credit_client.adjust_reservation(
            allocation_id,
            allocation["resource_id"],
            new_credits,
        )

    except CreditServiceError as error:
        handle_grpc_error(error)

    allocation["instance_type"] = data.instance_type
    allocation["instance_count"] = data.instance_count
    allocation["credits_reserved"] = new_credits

    await notify_subscribers(
        allocation["resource_id"],
        allocation_id,
        "updated",
    )

    return allocation


# --------------------------------------------------
# DELETE ALLOCATION
# --------------------------------------------------

@app.delete("/allocations/{allocation_id}")
async def delete_allocation(
    allocation_id: str,
    current_user: dict = Depends(require_admin),
):

    allocation = allocations.get(allocation_id)

    if allocation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Allocation not found.",
        )

    try:
        credit_client.release_reservation(
            allocation_id,
            allocation["resource_id"],
        )

    except CreditServiceError as error:
        handle_grpc_error(error)

    del allocations[allocation_id]

    await notify_subscribers(
        allocation["resource_id"],
        allocation_id,
        "cancelled",
    )

    return {
        "message": "Allocation deleted successfully.",
        "allocation_id": allocation_id,
    }


# --------------------------------------------------
# RESOURCE AVAILABILITY
# --------------------------------------------------

@app.get("/resources/{resource_id}/availability")
def get_resource_availability(
    resource_id: str,
    current_user: dict = Depends(get_current_user),
):

    try:
        result = credit_client.get_availability(resource_id)

    except CreditServiceError as error:
        handle_grpc_error(error)

    return {
        "resource_id": result.resource_id,
        "capacity": result.capacity,
        "reserved": result.reserved,
        "available": result.available,
    }
