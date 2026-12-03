"""Tests for explicit provider registration and lookup."""

from __future__ import annotations

import pytest

from backend.providers import (
    FakeProvider,
    ProviderConfigurationError,
    ProviderNotFoundError,
    ProviderRegistry,
)


def test_registry_registers_retrieves_and_lists_provider_names() -> None:
    registry = ProviderRegistry()
    provider = FakeProvider(provider_name="test-provider")

    registry.register(provider)

    assert registry.is_registered("test-provider")
    assert registry.get("test-provider") is provider
    assert registry.list_providers() == ["test-provider"]


def test_registry_rejects_duplicate_provider_names() -> None:
    registry = ProviderRegistry()
    registry.register(FakeProvider(provider_name="duplicate"))

    with pytest.raises(ProviderConfigurationError, match="already registered"):
        registry.register(FakeProvider(provider_name="duplicate"))


def test_registry_reports_unknown_provider() -> None:
    registry = ProviderRegistry()

    with pytest.raises(ProviderNotFoundError, match="not registered") as exc_info:
        registry.get("missing")

    assert exc_info.value.provider_name == "missing"
    assert registry.is_registered("missing") is False


def test_registry_rejects_blank_provider_names() -> None:
    registry = ProviderRegistry()

    with pytest.raises(ProviderConfigurationError, match="must not be empty"):
        registry.register(FakeProvider(provider_name=" "))
