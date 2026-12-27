"""FastAPI application: wiring of the driver, migrations, error handlers and routers."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db.driver import create_driver
from app.db.migrations import run_migrations
from app.errors import register_error_handlers
from app.routers import health
from app.settings import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Open the Neo4j driver and apply pending migrations for the app's lifetime."""
    async with create_driver(get_settings()) as driver:
        await run_migrations(driver)
        app.state.driver = driver
        yield


def create_app() -> FastAPI:
    """Build the API with error handlers and all routers under `/api/v1`."""
    app = FastAPI(title="TorqueMind API", lifespan=lifespan)
    register_error_handlers(app)
    app.include_router(health.router, prefix="/api/v1")
    return app


app = create_app()
