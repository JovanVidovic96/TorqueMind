"""Transaction helper: one managed Neo4j transaction per use case."""

from collections.abc import Awaitable, Callable

from neo4j import AsyncDriver, AsyncManagedTransaction


class Database:
    """Runs a unit of work in a read or write transaction.

    The driver retries transient errors, so `work` may run more than once and
    must not have side effects outside the transaction.
    """

    def __init__(self, driver: AsyncDriver) -> None:
        self._driver = driver

    async def read[T](
        self, work: Callable[[AsyncManagedTransaction], Awaitable[T]]
    ) -> T:
        """Run `work` in a read transaction; writes are rejected."""
        async with self._driver.session() as session:
            return await session.execute_read(work)

    async def write[T](
        self, work: Callable[[AsyncManagedTransaction], Awaitable[T]]
    ) -> T:
        """Run `work` in a write transaction; any exception rolls it back."""
        async with self._driver.session() as session:
            return await session.execute_write(work)
