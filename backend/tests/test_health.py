"""Tests for `GET /api/v1/health` with the database up and down."""

from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.mark.parametrize(
    ("database_up", "status_code", "body"),
    [
        (True, 200, {"status": "ok", "database": "up"}),
        (False, 503, {"status": "error", "database": "down"}),
    ],
)
def test_health(
    monkeypatch: pytest.MonkeyPatch,
    database_up: bool,
    status_code: int,
    body: dict[str, str],
) -> None:
    monkeypatch.setenv("NEO4J_PASSWORD", "test-password")
    monkeypatch.setattr("app.main.run_migrations", AsyncMock())
    monkeypatch.setattr(
        "app.routers.health.is_database_up", AsyncMock(return_value=database_up)
    )

    with TestClient(create_app()) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == status_code
    assert response.json() == body
