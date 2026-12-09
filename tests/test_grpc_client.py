
import sys
import uuid
from pathlib import Path

import grpc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "proto"))

import compute_credits_pb2 as pb2
import compute_credits_pb2_grpc as pb2_grpc


def main():
    resource_id = "4315-R1"
    allocation_id = f"manual-{uuid.uuid4().hex[:8]}"

    with grpc.insecure_channel("localhost:50051") as channel:
        stub = pb2_grpc.ComputeCreditsStub(channel)

        # 1. Read initial availability
        before = stub.GetAvailability(
            pb2.AvailabilityRequest(resource_id=resource_id)
        )
        print("Initial availability:", before.available)

        # 2. Reserve 3 credits
        reserved = stub.ReserveCredits(
            pb2.ReserveRequest(
                allocation_id=allocation_id,
                resource_id=resource_id,
                credits=3,
            )
        )
        print("After reservation:", reserved.available)

        # 3. Adjust reservation from 3 to 5
        adjusted = stub.AdjustReservation(
            pb2.AdjustRequest(
                allocation_id=allocation_id,
                resource_id=resource_id,
                new_credits=5,
            )
        )
        print("After adjustment:", adjusted.available)

        # 4. Release reservation
        released = stub.ReleaseReservation(
            pb2.ReleaseRequest(
                allocation_id=allocation_id,
                resource_id=resource_id,
            )
        )
        print("After release:", released.available)

        # 5. Verify duplicate release is rejected
        try:
            stub.ReleaseReservation(
                pb2.ReleaseRequest(
                    allocation_id=allocation_id,
                    resource_id=resource_id,
                )
            )
            raise AssertionError("Duplicate release was not rejected!")
        except grpc.RpcError as error:
            print("Duplicate release rejected:", error.code().name)

        print("\nAll gRPC integration checks passed!")


if __name__ == "__main__":
    main()

