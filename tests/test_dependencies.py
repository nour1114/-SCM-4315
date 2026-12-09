
import pytest
from fastapi import HTTPException

from services.service_a.dependencies import require_admin


def test_admin_is_allowed():
    user = {"username": "admin1", "role": "admin"}

    result = require_admin(user)

    assert result["role"] == "admin"


def test_regular_user_is_forbidden():
    user = {"username": "user1", "role": "user"}

    with pytest.raises(HTTPException) as exc_info:
        require_admin(user)

    assert exc_info.value.status_code == 403
