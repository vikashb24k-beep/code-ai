"""FastAPI application factory and ASGI entrypoint."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.app.api.v1 import api_v1_router
from backend.app.config import Settings, get_settings
from backend.app.core.logging import configure_logging, get_logger
from backend.app.database import Database, UsageLoggingProvider, UsageRepository
from backend.providers import OllamaProvider, ProviderRegistry


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Emit startup and shutdown lifecycle logs."""
    logger = get_logger("code_ai.app")
    settings: Settings = app.state.settings
    logger.info(
        "Starting Code AI backend",
        extra={
            "version": settings.app_version,
            "environment": settings.environment,
            "local_only": settings.local_only,
        },
    )
    try:
        yield
    finally:
        try:
            await app.state.provider_registry.aclose()
        finally:
            app.state.database.dispose()
            logger.info("Stopping Code AI backend")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    resolved_settings = settings or get_settings()
    configure_logging(
        level=resolved_settings.log_level,
        json_format=resolved_settings.log_json,
    )

    application = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        lifespan=lifespan,
    )
    application.state.settings = resolved_settings
    database = Database.from_settings(resolved_settings)
    provider_registry = ProviderRegistry()
    provider_registry.register(
        UsageLoggingProvider(
            OllamaProvider(settings=resolved_settings),
            UsageRepository(database),
        )
    )
    application.state.database = database
    application.state.provider_registry = provider_registry
    application.include_router(api_v1_router, prefix=resolved_settings.api_v1_prefix)
    return application


app = create_app()
