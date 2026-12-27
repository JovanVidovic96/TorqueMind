"""Neo4j driver creation and connectivity check."""

from neo4j import AsyncDriver, AsyncGraphDatabase
from neo4j.exceptions import DriverError, Neo4jError

from app.settings import Settings


def create_driver(settings: Settings) -> AsyncDriver:
    """Create the async driver; one per process, closed on shutdown."""
    return AsyncGraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_user, settings.neo4j_password.get_secret_value()),
    )


async def is_database_up(driver: AsyncDriver) -> bool:
    """Return whether Neo4j answers, without raising."""
    try:
        await driver.verify_connectivity()
    except (DriverError, Neo4jError):
        return False
    return True
