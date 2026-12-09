
import os
from datetime import datetime, timedelta, timezone

import jwt

JWT_SECRET = os.environ["JWT_SECRET"]

if len(JWT_SECRET) < 32:
    raise ValueError("JWT_SECRET must be at least 32 characters long.")

JWT_ALGORITHM = "HS256"
JWT_ISSUER = "SCM-4315"
JWT_AUDIENCE = "SCM-4315-API"
TOKEN_EXPIRE_MINUTES = 30


def create_access_token(username: str, role: str) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": username,
        "role": role,
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "iat": now,
        "exp": now + timedelta(minutes=TOKEN_EXPIRE_MINUTES),
    }

    return jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )


def verify_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        JWT_SECRET,
        algorithms=[JWT_ALGORITHM],
        issuer=JWT_ISSUER,
        audience=JWT_AUDIENCE,
    )
