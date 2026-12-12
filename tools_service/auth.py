import secrets

from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)

from app.config import settings
from app.knowledge.models import Identity
from tools_service.repository import get_identity


security = HTTPBearer(auto_error=False)


def authenticate(
        credentials: HTTPAuthorizationCredentials | None
        = Depends(security),
) -> Identity:

    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required",
        )

    token = credentials.credentials

    tokens = {
        "alice": settings.token_alice,
        "anton": settings.token_anton,
        "olga": settings.token_olga,
        "boris": settings.token_boris,
    }

    matches = [
        user_id
        for user_id, expected_token in tokens.items()
        if expected_token
           and secrets.compare_digest(
            token.encode(),
            expected_token.encode(),
        )
    ]

    if len(matches) == 1:
        identity = get_identity(matches[0])

        if identity is not None:
            return identity

    raise HTTPException(
        status_code=401,
        detail="Invalid access token",
    )