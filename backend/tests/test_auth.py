"""Tests for token validation (`current_user`) and role checks (`require_role`)."""

import time
from typing import Annotated, Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.auth.dependencies import (
    CurrentUser,
    CurrentUserDep,
    get_key_client,
    require_role,
)
from app.errors import register_error_handlers
from app.settings import get_settings

ISSUER = "http://localhost:8080/auth/realms/torquemind"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class FakeKeyClient:
    """Stands in for Keycloak's key endpoint and always returns `KEY`."""

    def get_signing_key_from_jwt(self, token: str) -> jwt.PyJWK:
        return jwt.PyJWK.from_dict(
            jwt.algorithms.RSAAlgorithm.to_jwk(KEY.public_key(), as_dict=True)
        )


def make_token(key: Any = KEY, **changes: Any) -> str:
    """Sign a valid owner token; `changes` override or add claims."""
    claims = {
        "iss": ISSUER,
        "aud": ["torquemind-api", "account"],
        "sub": "user-1",
        "exp": int(time.time()) + 300,
        "email": "ana@example.com",
        "name": "Ana",
        "realm_access": {"roles": ["owner", "default-roles-torquemind"]},
    } | changes
    return jwt.encode(claims, key, algorithm="RS256")


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """App with `/me` (any user) and `/admin` (admin role) using the fake keys."""
    monkeypatch.setenv("NEO4J_PASSWORD", "test-password")
    get_settings.cache_clear()
    app = FastAPI()
    register_error_handlers(app)
    app.dependency_overrides[get_key_client] = FakeKeyClient

    @app.get("/me")
    async def me(user: CurrentUserDep) -> CurrentUser:
        return user

    @app.get("/admin")
    async def admin(
        user: Annotated[CurrentUser, Depends(require_role("admin"))],
    ) -> str:
        return "ok"

    return TestClient(app)


def call(client: TestClient, path: str, token: str) -> Any:
    """GET `path` with `token` as bearer."""
    return client.get(path, headers={"Authorization": f"Bearer {token}"})


def test_valid_token_gives_current_user(client: TestClient) -> None:
    response = call(client, "/me", make_token())

    assert response.status_code == 200
    user = response.json()
    assert user["keycloakId"] == "user-1"
    assert user["email"] == "ana@example.com"
    assert set(user["roles"]) == {"owner", "default-roles-torquemind"}


def test_missing_token_is_unauthorized(client: TestClient) -> None:
    response = client.get("/me")

    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"


@pytest.mark.parametrize(
    "token",
    [
        make_token(key=OTHER_KEY),
        make_token(exp=int(time.time()) - 10),
        make_token(aud="someone-else"),
        make_token(iss="http://evil.example/realms/torquemind"),
        "not-a-token",
    ],
    ids=["other key", "expired", "wrong audience", "wrong issuer", "garbage"],
)
def test_invalid_token_is_unauthorized(client: TestClient, token: str) -> None:
    response = call(client, "/me", token)

    assert response.status_code == 401


def test_wrong_role_is_forbidden(client: TestClient) -> None:
    response = call(client, "/admin", make_token())

    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"


def test_right_role_is_allowed(client: TestClient) -> None:
    token = make_token(realm_access={"roles": ["owner", "admin"]})

    assert call(client, "/admin", token).status_code == 200
