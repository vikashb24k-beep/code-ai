"""Health endpoint for API v1."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from backend.app.config import Settings, get_settings
from backend.app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


def get_app_settings(request: Request) -> Settings:
    """Resolve settings from app state when available, otherwise global settings."""
    app_settings = getattr(request.app.state, "settings", None)
    return app_settings if isinstance(app_settings, Settings) else get_settings()


@router.get("/health", response_model=HealthResponse, summary="Service health check")
def health_check(
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> HealthResponse:
    """Return basic service health and active runtime metadata."""
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        local_only=settings.local_only,
        timestamp=datetime.now(UTC),
    )
