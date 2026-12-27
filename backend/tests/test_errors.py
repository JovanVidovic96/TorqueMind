"""Tests that every kind of error is returned as problem details."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app.errors import ApiError, register_error_handlers


class CarInput(BaseModel):
    """Request body used to trigger a validation error."""

    mileage: int = Field(ge=0)


@pytest.fixture
def client() -> TestClient:
    """App with routes that raise each kind of error."""
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/api-error")
    async def api_error() -> None:
        raise ApiError(403, "DISCLAIMER_REQUIRED", "Disclaimer not accepted")

    @app.get("/crash")
    async def crash() -> None:
        raise RuntimeError("secret detail")

    @app.post("/cars")
    async def add_car(car: CarInput) -> None:
        return None

    return TestClient(app, raise_server_exceptions=False)


def test_api_error_uses_problem_details(client: TestClient) -> None:
    response = client.get("/api-error")

    body = response.json()
    assert response.status_code == 403
    assert response.headers["content-type"] == "application/problem+json"
    assert body.pop("requestId")
    assert body == {
        "type": "https://torquemind.app/problems/disclaimer-required",
        "title": "Disclaimer not accepted",
        "status": 403,
        "code": "DISCLAIMER_REQUIRED",
        "instance": "/api-error",
    }


def test_validation_error_lists_fields(client: TestClient) -> None:
    response = client.post("/cars", json={"mileage": -1})

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert response.json()["errors"] == [
        {
            "field": "mileage",
            "message": "Input should be greater than or equal to 0",
            "code": "greater_than_equal",
        }
    ]


def test_unknown_path_returns_not_found(client: TestClient) -> None:
    response = client.get("/missing")

    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"


def test_unexpected_error_hides_details(client: TestClient) -> None:
    response = client.get("/crash")

    assert response.status_code == 500
    assert response.json()["code"] == "INTERNAL_ERROR"
    assert "secret detail" not in response.text
