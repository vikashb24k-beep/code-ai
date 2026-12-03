"""Safe, provider-independent errors raised by provider implementations."""


class ProviderError(Exception):
    """Base error for provider operations.

    `message` must be a user-safe summary; implementations should not pass raw
    provider payloads or credential-bearing exception strings here.
    """

    def __init__(
        self,
        message: str,
        *,
        provider_name: str | None = None,
        model: str | None = None,
    ) -> None:
        super().__init__(message)
        self.provider_name = provider_name
        self.model = model


class ProviderUnavailableError(ProviderError):
    """The provider cannot currently serve requests."""


class ModelNotFoundError(ProviderError):
    """The requested model is unknown or unavailable on the provider."""


class GenerationError(ProviderError):
    """A generation request failed for a reason other than timeout or availability."""


class ProviderConfigurationError(ProviderError):
    """The provider or registry configuration is invalid."""


class ProviderTimeoutError(ProviderError):
    """A provider operation exceeded its configured timeout."""


class ProviderNotFoundError(ProviderError):
    """The registry does not contain a provider with the requested name."""
