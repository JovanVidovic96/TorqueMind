from collections.abc import Iterator

import pytest
from testcontainers.community.neo4j import Neo4jContainer


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="session")
def neo4j_container() -> Iterator[Neo4jContainer]:
    with Neo4jContainer("neo4j:5.26-community") as container:
        yield container
