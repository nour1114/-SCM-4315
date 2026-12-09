from datetime import datetime, timedelta, timezone

import jwt
import pytest

from services.service_a.auth import (
    create_access_token,
    verify_access_token,
    JWT_SECRET,
    JWT_ALGORITHM,
    JWT_ISSUER,
    JWT_AUDIENCE,
)


def test_valid_token():
    token = create_access_token("nour", "user")

    payload = verify_access_token(token)

    assert payload["sub"] == "nour"
    assert payload["role"] == "user"


def test_invalid_signature():
    token = create_access_token("nour", "user")

    with pytest.raises(jwt.InvalidSignatureError):
        jwt.decode(
            token,
            "this-is-a-completely-wrong-secret-key",
            algorithms=[JWT_ALGORITHM],
            issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE,
        )


def test_expired_token():
    now = datetime.now(timezone.utc)

    payload = {
        "sub": "nour",
        "role": "user",
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "iat": now - timedelta(minutes=10),
        "exp": now - timedelta(minutes=5),
    }

    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

    with pytest.raises(jwt.ExpiredSignatureError):
        verify_access_token(token)