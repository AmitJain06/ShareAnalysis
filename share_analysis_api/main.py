"""FastAPI application entry point."""

from fastapi import FastAPI

from share_analysis_api.routers.health import router as health_router
from share_analysis_api.routers.notebooks import router as notebooks_router

app = FastAPI(
    title="Share Analysis API",
    description="API foundation for share analysis services.",
    version="0.1.0",
)
app.include_router(health_router)
app.include_router(notebooks_router)


@app.get("/", tags=["General"])
async def root() -> dict[str, str]:
    """Return the service name and documentation location."""
    return {"name": app.title, "version": app.version, "docs": "/docs"}
