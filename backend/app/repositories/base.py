from typing import Any

from neo4j import AsyncManagedTransaction


async def fetch_one(
    tx: AsyncManagedTransaction, query: str, /, **params: Any
) -> dict[str, Any] | None:
    result = await tx.run(query, params)
    record = await result.single()
    return record.data() if record else None


async def fetch_all(
    tx: AsyncManagedTransaction, query: str, /, **params: Any
) -> list[dict[str, Any]]:
    result = await tx.run(query, params)
    return await result.data()
