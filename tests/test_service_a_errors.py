import pytest
from fastapi import HTTPException

from services.service_a.main import handle_grpc_error
from services.service_a.grpc_client import CreditServiceError


def test_not_found_grpc_error_maps_to_404():
    error = CreditServiceError("NOT_FOUND", "Unknown resource ID")

    with pytest.raises(HTTPException) as exc_info:
        handle_grpc_error(error)

    assert exc_info.value.status_code == 404