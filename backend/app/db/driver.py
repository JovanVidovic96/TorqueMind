from neo4j import AsyncDriver, AsyncGraphDatabase
from neo4j.exceptions import DriverError, Neo4jError

from app.settings import Settings


def create_driver(settings: Settings) -> AsyncDriver:
    return AsyncGraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_user, settings.neo4j_password.get_secret_value()),
    )


async def is_database_up(driver: AsyncDriver) -> bool:
    try:
        await driver.verify_connectivity()
    except (DriverError, Neo4jError):
        return False
    return True
