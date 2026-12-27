"""Shared pytest fixtures: a Neo4j test container and a `Database` on it."""

from collections.abc import AsyncIterator, Iterator

import pytest
from testcontainers.community.neo4j import Neo4jContainer

from app.db.driver import create_driver
from app.db.transactions import Database
from app.settings import Settings


@pytest.fixture
def anyio_backend() -> str:
    """Run async tests on asyncio only."""
    return "asyncio"


@pytest.fixture(scope="session")
def neo4j_container() -> Iterator[Neo4jContainer]:
    """Start one Neo4j container for the whole test session."""
    with Neo4jContainer("neo4j:5.26-community") as container:
        yield container


@pytest.fixture
async def database(neo4j_container: Neo4jContainer) -> AsyncIterator[Database]:
    """Give a `Database` on the test container and empty the graph afterwards."""
    settings = Settings(
        neo4j_uri=neo4j_container.get_connection_url(),
        neo4j_user=neo4j_container.username,
        neo4j_password=neo4j_container.password,
    )
    async with create_driver(settings) as driver:
        yield Database(driver)
        await driver.execute_query("MATCH (n) DETACH DELETE n")
