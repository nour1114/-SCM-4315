from services.service_a.grpc_client import CreditServiceClient, CreditServiceError

client = CreditServiceClient()

try:
    client.get_availability("4315-R9")

except CreditServiceError as error:
    print("gRPC error code:", error.code)
    print("Message:", error.message)

finally:
    client.close()