from collections.abc import Awaitable, Callable

from neo4j import AsyncDriver, AsyncManagedTransaction


class Database:
    def __init__(self, driver: AsyncDriver) -> None:
        self._driver = driver

    async def read[T](
        self, work: Callable[[AsyncManagedTransaction], Awaitable[T]]
    ) -> T:
        async with self._driver.session() as session:
            return await session.execute_read(work)

    async def write[T](
        self, work: Callable[[AsyncManagedTransaction], Awaitable[T]]
    ) -> T:
        async with self._driver.session() as session:
            return await session.execute_write(work)
