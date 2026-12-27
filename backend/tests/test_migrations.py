"""Tests for the migration runner against a real Neo4j."""

from pathlib import Path

import pytest
from testcontainers.community.neo4j import Neo4jContainer

from app.db.driver import create_driver
from app.db.migrations import load_migrations, run_migrations
from app.settings import Settings


@pytest.mark.anyio
async def test_migrations_run_once(neo4j_container: Neo4jContainer) -> None:
    settings = Settings(
        neo4j_uri=neo4j_container.get_connection_url(),
        neo4j_user=neo4j_container.username,
        neo4j_password=neo4j_container.password,
    )

    async with create_driver(settings) as driver:
        first_run = await run_migrations(driver)
        second_run = await run_migrations(driver)
        constraints = await driver.execute_query("SHOW CONSTRAINTS")

    assert first_run == ["V001", "V002", "V003", "V004"]
    assert second_run == []
    assert len(constraints.records) == 25


def test_invalid_file_name_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "V001_wrong.cypher").touch()

    with pytest.raises(ValueError, match="V001_wrong.cypher"):
        load_migrations(tmp_path)
