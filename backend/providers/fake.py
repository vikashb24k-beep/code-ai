"""Deterministic in-process provider for tests and interface examples."""

from __future__ import annotations

import time
from collections.abc import AsyncIterator

from backend.providers.base import BaseLLMProvider
from backend.providers.exceptions import ModelNotFoundError
from backend.providers.schemas import (
    GenerationRequest,
    GenerationResponse,
    ModelInfo,
    ProviderHealth,
    StreamChunk,
)


class FakeProvider(BaseLLMProvider):
    """Return configured text without network access or model dependencies."""

    def __init__(
        self,
        *,
        provider_name: str = "fake",
        model_id: str = "fake-model",
        response_text: str = "Fake response",
        chunk_size: int = 8,
    ) -> None:
        if chunk_size < 1:
            raise ValueError("chunk_size must be greater than zero.")
        self._name = provider_name
        self._model_id = model_id
        self._response_text = response_text
        self._chunk_size = chunk_size

    @property
    def name(self) -> str:
        return self._name

    def _validate_model(self, model: str) -> None:
        if model != self._model_id:
            raise ModelNotFoundError(
                f"Model '{model}' is not available.", provider_name=self.name, model=model
            )

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        model = request.model or self._model_id
        self._validate_model(model)
        started = time.perf_counter()
        return GenerationResponse(
            text=self._response_text,
            provider_name=self.name,
            model=model,
            duration_seconds=time.perf_counter() - started,
            finish_reason="stop",
            metadata={"fake": True},
        )

    async def stream(self, request: GenerationRequest) -> AsyncIterator[StreamChunk]:
        model = request.model or self._model_id
        self._validate_model(model)
        text = self._response_text
        for offset in range(0, len(text), self._chunk_size):
            is_last_chunk = offset + self._chunk_size >= len(text)
            yield StreamChunk(
                text=text[offset : offset + self._chunk_size],
                provider_name=self.name,
                model=model,
                finish_reason="stop" if is_last_chunk else None,
                metadata={"fake": True},
            )

    async def health_check(self) -> ProviderHealth:
        started = time.perf_counter()
        return ProviderHealth(
            provider_name=self.name,
            available=True,
            response_time_seconds=time.perf_counter() - started,
        )

    async def list_models(self) -> list[ModelInfo]:
        return [
            ModelInfo(
                id=self._model_id,
                display_name="Fake model",
                metadata={"fake": True},
            )
        ]

    async def get_model_info(self, model: str) -> ModelInfo:
        self._validate_model(model)
        return (await self.list_models())[0]

    async def aclose(self) -> None:
        """The fake provider owns no resources."""
