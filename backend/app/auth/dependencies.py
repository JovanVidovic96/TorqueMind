"""Authentication dependencies: Keycloak token validation and role checks."""

from collections.abc import Callable
from functools import lru_cache
from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.errors import ApiError
from app.models.base import ApiModel
from app.settings import get_settings

bearer = HTTPBearer(auto_error=False)


class CurrentUser(ApiModel):
    """The caller, taken from the claims of a valid access token."""

    keycloak_id: str
    email: str
    name: str
    roles: frozenset[str]


@lru_cache
def get_key_client() -> jwt.PyJWKClient:
    """Return the client for Keycloak's signing keys, cached for 10 minutes."""
    issuer = get_settings().keycloak_issuer
    return jwt.PyJWKClient(f"{issuer}/protocol/openid-connect/certs", lifespan=600)


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    key_client: Annotated[jwt.PyJWKClient, Depends(get_key_client)],
) -> CurrentUser:
    """Validate the bearer token and return its user.

    Checks signature, issuer, audience and expiry. Raises 401 for a missing or
    invalid token and 503 when Keycloak's keys cannot be fetched.
    """
    if credentials is None:
        raise ApiError(401, "UNAUTHORIZED", "Login required")
    settings = get_settings()
    try:
        key = key_client.get_signing_key_from_jwt(credentials.credentials)
        claims = jwt.decode(
            credentials.credentials,
            key,
            algorithms=["RS256"],
            audience=settings.keycloak_audience,
            issuer=settings.keycloak_issuer,
            options={"require": ["exp", "iss", "aud", "sub"]},
        )
    except jwt.PyJWKClientConnectionError as error:
        raise ApiError(503, "AUTH_UNAVAILABLE", "Login service unavailable") from error
    except jwt.PyJWTError as error:
        raise ApiError(401, "UNAUTHORIZED", "Invalid or expired token") from error
    return CurrentUser(
        keycloak_id=claims["sub"],
        email=claims.get("email", ""),
        name=claims.get("name", ""),
        roles=frozenset(claims.get("realm_access", {}).get("roles", [])),
    )


CurrentUserDep = Annotated[CurrentUser, Depends(current_user)]


def require_role(*roles: str) -> Callable[[CurrentUser], CurrentUser]:
    """Return a dependency that allows users with at least one of `roles`, else 403."""

    def check(user: CurrentUserDep) -> CurrentUser:
        if user.roles.isdisjoint(roles):
            raise ApiError(403, "FORBIDDEN", "Not allowed for your role")
        return user

    return check
