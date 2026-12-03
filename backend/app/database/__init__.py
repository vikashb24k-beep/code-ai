"""Persistence primitives for providers, models, and LLM usage."""

from backend.app.database.config import (
    Database,
    default_database_path,
    ensure_sqlite_parent,
    resolve_database_url,
)
from backend.app.database.exceptions import (
    DatabaseRepositoryError,
    DuplicateRecordError,
    RecordNotFoundError,
)
from backend.app.database.models import Base, Model, ModelUsage, Provider
from backend.app.database.repositories import ModelRepository, ProviderRepository, UsageRepository
from backend.app.database.schemas import (
    ModelCreate,
    ModelUpdate,
    ProviderCreate,
    ProviderUpdate,
    UsageRecordCreate,
    UsageSummary,
)
from backend.app.database.usage_logging import UsageLoggingProvider

__all__ = [
    "Base",
    "Database",
    "DatabaseRepositoryError",
    "DuplicateRecordError",
    "Model",
    "ModelCreate",
    "ModelRepository",
    "ModelUpdate",
    "ModelUsage",
    "Provider",
    "ProviderCreate",
    "ProviderRepository",
    "ProviderUpdate",
    "RecordNotFoundError",
    "UsageLoggingProvider",
    "UsageRecordCreate",
    "UsageRepository",
    "UsageSummary",
    "default_database_path",
    "ensure_sqlite_parent",
    "resolve_database_url",
]
