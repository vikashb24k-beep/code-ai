"""Tests for the Code AI FastAPI scaffold, settings, logging, and health endpoint."""

from __future__ import annotations

import json
import logging

import pytest
from fastapi.testclient import TestClient

from backend.app.config.settings import Settings, get_settings
from backend.app.core.logging import StructuredJsonFormatter, configure_logging
from backend.app.main import create_app


def test_health_endpoint_returns_ok() -> None:
    """GET /api/v1/health returns 200 and expected metadata."""
    settings = Settings(environment="test", log_level="WARNING")
    app = create_app(settings=settings)

    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["app_name"] == "Code AI"
    assert payload["version"] == "0.1.0"
    assert payload["environment"] == "test"
    assert payload["local_only"] is True
    assert "timestamp" in payload


def test_settings_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pydantic settings reads CODE_AI_* environment variables."""
    monkeypatch.setenv("CODE_AI_LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("CODE_AI_PORT", "9001")
    get_settings.cache_clear()
    try:
        settings = get_settings()
        assert settings.log_level == "DEBUG"
        assert settings.port == 9001
    finally:
        get_settings.cache_clear()


def test_structured_json_formatter_outputs_valid_json() -> None:
    """StructuredJsonFormatter emits valid JSON with message and context."""
    formatter = StructuredJsonFormatter()
    record = logging.LogRecord(
        name="code_ai.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="health checked",
        args=(),
        exc_info=None,
    )
    record.request_id = "req-123"

    parsed = json.loads(formatter.format(record))
    assert parsed["level"] == "INFO"
    assert parsed["logger"] == "code_ai.test"
    assert parsed["message"] == "health checked"
    assert parsed["context"] == {"request_id": "req-123"}
    assert "timestamp" in parsed


def test_configure_logging_sets_level() -> None:
    """configure_logging updates root logger level cleanly."""
    configure_logging(level="WARNING", json_format=True)
    root = logging.getLogger()
    assert root.level == logging.WARNING
    assert len(root.handlers) == 1
    assert isinstance(root.handlers[0].formatter, StructuredJsonFormatter)
