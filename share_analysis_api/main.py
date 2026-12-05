"""FastAPI application entry point."""

import os
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from share_analysis_db import Database

from share_analysis_api.routers.health import router as health_router
from share_analysis_api.routers.notebooks import router as notebooks_router
from share_analysis_api.routers.options import router as options_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create one lazy database pool per API process when configured."""
    database = Database.from_env() if os.environ.get("DATABASE_URL", "").strip() else None
    app.state.database = database
    try:
        yield
    finally:
        if database is not None:
            database.dispose()

app = FastAPI(
    title="Share Analysis API",
    description="API foundation for share analysis services.",
    version="0.1.0",
    lifespan=lifespan,
)
app.include_router(health_router)
app.include_router(notebooks_router)
app.include_router(options_router)


@app.get("/", tags=["General"])
async def root() -> dict[str, str]:
    """Return the service name and documentation location."""
    return {"name": app.title, "version": app.version, "docs": "/docs"}
