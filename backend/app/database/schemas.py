"""Validated inputs and summaries for database repository operations."""

from __future__ import annotations

from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProviderCreate(BaseModel):
    """Fields required to register a provider without credentials."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    provider_type: str = Field(min_length=1, max_length=100)
    base_url: str | None = Field(default=None, max_length=2048)
    enabled: bool = True

    @field_validator("name", "provider_type")
    @classmethod
    def _trim_required_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Value must not be empty or whitespace.")
        return normalized

    @field_validator("base_url")
    @classmethod
    def _reject_url_credentials(cls, value: str | None) -> str | None:
        if value is None:
            return None
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("Base URL must be a valid HTTP(S) URL.")
        if parsed.username is not None or parsed.password is not None or parsed.query:
            raise ValueError("Base URL must not contain credentials or query parameters.")
        if parsed.fragment:
            raise ValueError("Base URL must not contain a fragment.")
        return value.rstrip("/")


class ProviderUpdate(BaseModel):
    """Mutable provider properties."""

    model_config = ConfigDict(extra="forbid")

    provider_type: str | None = Field(default=None, min_length=1, max_length=100)
    base_url: str | None = Field(default=None, max_length=2048)
    enabled: bool | None = None


class ModelCreate(BaseModel):
    """Fields required to add a model to a provider."""

    model_config = ConfigDict(extra="forbid")

    provider_id: int = Field(gt=0)
    model_identifier: str = Field(min_length=1, max_length=255)
    display_name: str | None = Field(default=None, max_length=255)
    context_length: int | None = Field(default=None, gt=0)
    capabilities: list[str] | None = None
    enabled: bool = True

    @field_validator("model_identifier")
    @classmethod
    def _trim_model_identifier(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Model identifier must not be empty or whitespace.")
        return normalized


class ModelUpdate(BaseModel):
    """Mutable model properties."""

    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, max_length=255)
    context_length: int | None = Field(default=None, gt=0)
    capabilities: list[str] | None = None
    enabled: bool | None = None


class UsageRecordCreate(BaseModel):
    """Generation-attempt data that excludes prompt and response content."""

    model_config = ConfigDict(extra="forbid")

    provider: str = Field(min_length=1, max_length=100)
    model: str | None = Field(default=None, max_length=255)
    task_type: str = Field(default="generation", min_length=1, max_length=100)
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    latency: float | None = Field(default=None, ge=0.0)
    success: bool = False
    error: str | None = None


class UsageSummary(BaseModel):
    """Aggregated usage totals for the requested filters."""

    record_count: int
    success_count: int
    failure_count: int
    input_tokens: int
    output_tokens: int
    average_latency: float | None = None
