"""Application settings loaded via pydantic-settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from backend.app.config.user_config import user_config_path


class Settings(BaseSettings):
    """Runtime configuration for the Code AI backend."""

    model_config = SettingsConfigDict(
        env_prefix="CODE_AI_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Code AI"
    app_version: str = "0.1.0"
    environment: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_json: bool = False
    api_v1_prefix: str = "/api/v1"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    local_only: bool = True
    database_url: str | None = None
    ollama_base_url: str = "http://localhost:11434"
    ollama_connection_timeout_seconds: float = Field(default=5.0, gt=0.0)
    ollama_generation_timeout_seconds: float = Field(default=120.0, gt=0.0)
    ollama_default_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    ollama_default_max_tokens: int | None = Field(default=None, gt=0)
    ollama_default_model: str | None = None


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings with user config and project dotenv sources."""
    return Settings(_env_file=(".env", user_config_path()))
