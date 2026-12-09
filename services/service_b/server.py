"""gRPC server for the Compute Credits service."""
from concurrent import futures
from pathlib import Path
import sys
import grpc

ROOT = Path(__file__).resolve().parents[2]
PROTO_DIR = ROOT / "proto"
sys.path.insert(0, str(PROTO_DIR))

import compute_credits_pb2 as pb2
import compute_credits_pb2_grpc as pb2_grpc
from services.service_b.credit_manager import CreditManager


class ComputeCreditsServicer(pb2_grpc.ComputeCreditsServicer):
    def __init__(self, manager: CreditManager | None = None):
        self.manager = manager or CreditManager()

    def GetAvailability(self, request, context):
        try:
            data = self.manager.get_availability(request.resource_id)
            return pb2.AvailabilityResponse(**data)
        except ValueError as exc:
            context.abort(grpc.StatusCode.NOT_FOUND, str(exc))

    def ReserveCredits(self, request, context):
        try:
            data = self.manager.reserve(
                request.allocation_id, request.resource_id, request.credits
            )
            return pb2.ReservationResponse(**data)
        except ValueError as exc:
            context.abort(grpc.StatusCode.FAILED_PRECONDITION, str(exc))

    def AdjustReservation(self, request, context):
        try:
            data = self.manager.adjust(
                request.allocation_id, request.resource_id, request.new_credits
            )
            return pb2.ReservationResponse(**data)
        except ValueError as exc:
            context.abort(grpc.StatusCode.FAILED_PRECONDITION, str(exc))

    def ReleaseReservation(self, request, context):
        try:
            data = self.manager.release(request.allocation_id, request.resource_id)
            return pb2.ReservationResponse(**data)
        except ValueError as exc:
            context.abort(grpc.StatusCode.FAILED_PRECONDITION, str(exc))


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    pb2_grpc.add_ComputeCreditsServicer_to_server(ComputeCreditsServicer(), server)
    server.add_insecure_port("[::]:50051")
    server.start()
    print("SCM-4315 Compute Credits gRPC service listening on port 50051")
    server.wait_for_termination()


if __name__ == "__main__":
    serve()
