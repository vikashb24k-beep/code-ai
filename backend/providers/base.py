"""Abstract provider contract shared by local and optional hosted LLM adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from backend.providers.schemas import (
    GenerationRequest,
    GenerationResponse,
    ModelInfo,
    ProviderHealth,
    StreamChunk,
)


class BaseLLMProvider(ABC):
    """Provider-independent asynchronous interface for model operations."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Stable provider identifier used by the registry."""

    @abstractmethod
    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        """Generate a complete response for a validated request."""

    @abstractmethod
    def stream(self, request: GenerationRequest) -> AsyncIterator[StreamChunk]:
        """Return an async iterator yielding response chunks as they arrive."""

    @abstractmethod
    async def health_check(self) -> ProviderHealth:
        """Return provider availability without leaking credentials."""

    @abstractmethod
    async def list_models(self) -> list[ModelInfo]:
        """List models and only the metadata known by this provider."""

    @abstractmethod
    async def get_model_info(self, model: str) -> ModelInfo:
        """Return metadata for a model or raise ModelNotFoundError."""

    async def aclose(self) -> None:
        """Release provider resources; override only when the provider owns resources."""
        return None
