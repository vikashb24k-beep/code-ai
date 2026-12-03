"""Explicit provider registration and lookup without provider activation."""

from backend.providers.base import BaseLLMProvider
from backend.providers.exceptions import ProviderConfigurationError, ProviderNotFoundError


class ProviderRegistry:
    """In-memory registry; registering a provider does not perform I/O."""

    def __init__(self) -> None:
        self._providers: dict[str, BaseLLMProvider] = {}

    def register(self, provider: BaseLLMProvider) -> None:
        """Register a provider by its stable name, rejecting duplicate names."""
        name = provider.name
        if not name.strip():
            raise ProviderConfigurationError("Provider name must not be empty.")
        if name in self._providers:
            raise ProviderConfigurationError(
                f"Provider '{name}' is already registered.", provider_name=name
            )
        self._providers[name] = provider

    def get(self, name: str) -> BaseLLMProvider:
        """Return a registered provider or raise ProviderNotFoundError."""
        try:
            return self._providers[name]
        except KeyError as exc:
            raise ProviderNotFoundError(
                f"Provider '{name}' is not registered.", provider_name=name
            ) from exc

    def list_providers(self) -> list[str]:
        """Return registered provider names in registration order."""
        return list(self._providers)

    def is_registered(self, name: str) -> bool:
        """Return whether a provider name is registered."""
        return name in self._providers

    async def aclose(self) -> None:
        """Close registered providers and release their owned resources."""
        for provider in self._providers.values():
            await provider.aclose()
