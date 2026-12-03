"""Tests for provider error types and safe contextual fields."""

from __future__ import annotations

import pytest

from backend.providers.exceptions import (
    GenerationError,
    ModelNotFoundError,
    ProviderConfigurationError,
    ProviderError,
    ProviderNotFoundError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)


@pytest.mark.parametrize(
    "error_type",
    [
        ProviderUnavailableError,
        ModelNotFoundError,
        GenerationError,
        ProviderConfigurationError,
        ProviderTimeoutError,
        ProviderNotFoundError,
    ],
)
def test_provider_exceptions_share_base_and_preserve_safe_context(
    error_type: type[ProviderError],
) -> None:
    error = error_type("Safe summary", provider_name="local", model="model-a")

    assert isinstance(error, ProviderError)
    assert str(error) == "Safe summary"
    assert error.provider_name == "local"
    assert error.model == "model-a"
