"""Migration runner: applies `migrations/V###__name.cypher` files once, in order."""

import re
from dataclasses import dataclass
from pathlib import Path

from neo4j import AsyncDriver

MIGRATIONS_DIR = Path(__file__).parents[2] / "migrations"
FILE_NAME = re.compile(r"(V\d{3})__(\w+)\.cypher")


@dataclass(frozen=True)
class Migration:
    """One migration file split into its Cypher statements."""

    version: str
    name: str
    statements: list[str]


def load_migrations(directory: Path) -> list[Migration]:
    """Read all migration files sorted by version; statements end with `;`.

    Raises `ValueError` for a file name that does not match `V###__name.cypher`.
    """
    migrations = []
    for path in sorted(directory.glob("*.cypher")):
        match = FILE_NAME.fullmatch(path.name)
        if match is None:
            raise ValueError(f"Invalid migration file name: {path.name}")
        parts = path.read_text(encoding="utf-8").split(";")
        statements = [part.strip() for part in parts if part.strip()]
        migrations.append(Migration(match[1], match[2], statements))
    return migrations


async def run_migrations(
    driver: AsyncDriver, directory: Path = MIGRATIONS_DIR
) -> list[str]:
    """Apply migrations not yet recorded as `(:__Migration)` nodes.

    Returns the versions applied in this run.
    """
    result = await driver.execute_query(
        "MATCH (m:__Migration) RETURN m.version AS version"
    )
    applied = {record["version"] for record in result.records}

    executed = []
    for migration in load_migrations(directory):
        if migration.version in applied:
            continue
        for statement in migration.statements:
            await driver.execute_query(statement)
        await driver.execute_query(
            "CREATE (:__Migration {version: $version, name: $name, appliedAt: datetime()})",
            version=migration.version,
            name=migration.name,
        )
        executed.append(migration.version)
    return executed
