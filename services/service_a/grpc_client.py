
import sys
import os
from pathlib import Path

import grpc

# Add the generated protobuf files to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROTO_DIR = PROJECT_ROOT / "proto"

if str(PROTO_DIR) not in sys.path:
    sys.path.insert(0, str(PROTO_DIR))

import compute_credits_pb2 as pb2
import compute_credits_pb2_grpc as pb2_grpc


class CreditServiceError(Exception):
    """Raised when Service B cannot complete a gRPC operation."""

    def __init__(self, code, message):
        self.code = code
        self.message = message
        super().__init__(f"{code}: {message}")


class CreditServiceClient:
    """gRPC client used by Service A to communicate with Service B."""

    def __init__(self, address=None):
        address = address or os.getenv(
            "CREDIT_SERVICE_ADDRESS",
            "localhost:50051"
        )
        self.channel = grpc.insecure_channel(address)
        self.stub = pb2_grpc.ComputeCreditsStub(self.channel)

    def _execute(self, rpc_call, request):
        try:
            return rpc_call(request, timeout=5)

        except grpc.RpcError as error:
            code = error.code().name
            message = error.details() or "Credit service unavailable."
            raise CreditServiceError(code, message) from error

    def get_availability(self, resource_id):
        request = pb2.AvailabilityRequest(resource_id=resource_id)
        return self._execute(self.stub.GetAvailability, request)

    def reserve_credits(self, allocation_id, resource_id, credits):
        request = pb2.ReserveRequest(
            allocation_id=allocation_id,
            resource_id=resource_id,
            credits=credits
        )
        return self._execute(self.stub.ReserveCredits, request)

    def adjust_reservation(self, allocation_id, resource_id, new_credits):
        request = pb2.AdjustRequest(
            allocation_id=allocation_id,
            resource_id=resource_id,
            new_credits=new_credits
        )
        return self._execute(self.stub.AdjustReservation, request)

    def release_reservation(self, allocation_id, resource_id):
        request = pb2.ReleaseRequest(
            allocation_id=allocation_id,
            resource_id=resource_id
        )
        return self._execute(self.stub.ReleaseReservation, request)

    def close(self):
        self.channel.close()
