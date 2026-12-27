"""Tests for read and write transactions and the repository helpers."""

import pytest
from neo4j import AsyncManagedTransaction
from neo4j.exceptions import ClientError

from app.db.transactions import Database
from app.errors import ApiError
from app.repositories.base import fetch_all, fetch_one

pytestmark = pytest.mark.anyio

CREATE_CAR = "CREATE (c:Car {name: $name}) RETURN c.name AS name"
LIST_CARS = "MATCH (c:Car) RETURN c.name AS name ORDER BY name"
FIND_CAR = "MATCH (c:Car {name: $name}) RETURN c.name AS name"


async def test_write_saves_all_steps(database: Database) -> None:
    async def work(tx: AsyncManagedTransaction) -> None:
        await fetch_one(tx, CREATE_CAR, name="Golf")
        await fetch_one(tx, CREATE_CAR, name="Astra")

    await database.write(work)

    cars = await database.read(lambda tx: fetch_all(tx, LIST_CARS))
    assert cars == [{"name": "Astra"}, {"name": "Golf"}]


async def test_error_rolls_back_all_steps(database: Database) -> None:
    async def work(tx: AsyncManagedTransaction) -> None:
        await fetch_one(tx, CREATE_CAR, name="Golf")
        raise ApiError(422, "INVALID_ENGINE", "Engine not offered")

    with pytest.raises(ApiError):
        await database.write(work)

    assert await database.read(lambda tx: fetch_all(tx, LIST_CARS)) == []


async def test_fetch_one_returns_none_when_missing(database: Database) -> None:
    car = await database.read(lambda tx: fetch_one(tx, FIND_CAR, name="Golf"))

    assert car is None


async def test_read_cannot_write(database: Database) -> None:
    with pytest.raises(ClientError):
        await database.read(lambda tx: fetch_one(tx, CREATE_CAR, name="Golf"))
