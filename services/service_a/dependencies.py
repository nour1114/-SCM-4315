
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from services.service_a.auth import verify_access_token


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")


def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:

    try:
        payload = verify_access_token(token)

        username = payload.get("sub")
        role = payload.get("role")

        if not username or role not in ("user", "admin"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return {
            "username": username,
            "role": role,
        }

    except Exception as error:

        if isinstance(error, HTTPException):
            raise

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error


def require_admin(
    current_user: dict = Depends(get_current_user),
) -> dict:

    if current_user["role"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required.",
        )

    return current_user
