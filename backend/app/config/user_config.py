"""User-scoped CLI configuration storage for non-secret Ollama settings."""

from __future__ import annotations

import json
import math
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

_CONFIG_SETTINGS: dict[str, tuple[str, str, Callable[[str], object]]] = {
    "ollama-base-url": ("CODE_AI_OLLAMA_BASE_URL", "ollama_base_url", str),
    "default-model": ("CODE_AI_OLLAMA_DEFAULT_MODEL", "ollama_default_model", str),
    "connection-timeout": (
        "CODE_AI_OLLAMA_CONNECTION_TIMEOUT_SECONDS",
        "ollama_connection_timeout_seconds",
        float,
    ),
    "generation-timeout": (
        "CODE_AI_OLLAMA_GENERATION_TIMEOUT_SECONDS",
        "ollama_generation_timeout_seconds",
        float,
    ),
    "temperature": ("CODE_AI_OLLAMA_DEFAULT_TEMPERATURE", "ollama_default_temperature", float),
    "max-tokens": ("CODE_AI_OLLAMA_DEFAULT_MAX_TOKENS", "ollama_default_max_tokens", int),
}


def user_config_path() -> Path:
    """Return the user config file path without creating it."""
    if sys.platform == "win32":
        config_dir = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        config_dir = Path.home() / "Library" / "Application Support"
    else:
        config_dir = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return config_dir / "code-ai" / "config.env"


def set_user_config_value(key: str, value: str) -> Path:
    """Validate and persist one allow-listed setting in the user config file."""
    try:
        environment_name, field_name, parser = _CONFIG_SETTINGS[key]
    except KeyError as exc:
        supported = ", ".join(sorted(_CONFIG_SETTINGS))
        raise ValueError(f"Unknown setting '{key}'. Supported settings: {supported}.") from exc

    try:
        parsed_value = parser(value)
        if isinstance(parsed_value, str):
            parsed_value = parsed_value.strip()
            if "\n" in parsed_value or "\r" in parsed_value:
                raise ValueError
        if isinstance(parsed_value, float) and not math.isfinite(parsed_value):
            raise ValueError
        if field_name == "ollama_default_model" and not str(parsed_value).strip():
            raise ValueError

        from backend.app.config.settings import Settings, get_settings

        validated_settings = Settings(_env_file=None, **{field_name: parsed_value})
        if field_name == "ollama_base_url":
            from backend.providers.exceptions import ProviderConfigurationError
            from backend.providers.ollama import OllamaProvider

            try:
                OllamaProvider(settings=validated_settings)
            except ProviderConfigurationError as exc:
                raise ValueError("Invalid Ollama base URL.") from exc
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid value for setting '{key}'.") from exc

    config_file = user_config_path()
    existing_lines = (
        config_file.read_text(encoding="utf-8").splitlines() if config_file.exists() else []
    )
    serialized_value = (
        json.dumps(parsed_value) if isinstance(parsed_value, str) else str(parsed_value)
    )
    setting_line = f"{environment_name}={serialized_value}"
    updated_lines: list[str] = []
    inserted = False

    for line in existing_lines:
        stripped = line.strip()
        assignment = stripped.removeprefix("export ").partition("=")[0]
        if assignment == environment_name:
            if not inserted:
                updated_lines.append(setting_line)
                inserted = True
            continue
        updated_lines.append(line)

    if not inserted:
        updated_lines.append(setting_line)

    config_file.parent.mkdir(parents=True, exist_ok=True)
    config_file.write_text("\n".join(updated_lines) + "\n", encoding="utf-8")
    get_settings.cache_clear()
    return config_file


def config_display_values(settings: Any) -> dict[str, str]:
    """Return only non-secret settings supported by the CLI config command."""
    try:
        parsed_url = urlsplit(settings.ollama_base_url)
    except ValueError:
        display_url = "[invalid URL]"
    else:
        display_url = (
            "[redacted URL]"
            if (
                parsed_url.username is not None
                or parsed_url.password is not None
                or parsed_url.query
            )
            else settings.ollama_base_url
        )
    return {
        "ollama-base-url": display_url,
        "default-model": settings.ollama_default_model or "(not set)",
        "connection-timeout": str(settings.ollama_connection_timeout_seconds),
        "generation-timeout": str(settings.ollama_generation_timeout_seconds),
        "temperature": str(settings.ollama_default_temperature),
        "max-tokens": (
            str(settings.ollama_default_max_tokens)
            if settings.ollama_default_max_tokens is not None
            else "(provider default)"
        ),
    }
