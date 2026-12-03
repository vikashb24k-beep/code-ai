"""Contract tests for the abstract LLM provider interface and fake provider."""

from __future__ import annotations

import asyncio
import inspect

import pytest

from backend.providers import (
    BaseLLMProvider,
    FakeProvider,
    GenerationRequest,
    ModelNotFoundError,
)


def test_base_provider_requires_all_contract_methods() -> None:
    assert inspect.isabstract(BaseLLMProvider)
    assert {
        "generate",
        "stream",
        "health_check",
        "list_models",
        "get_model_info",
        "name",
    }.issubset(BaseLLMProvider.__abstractmethods__)


def test_fake_provider_implements_complete_provider_contract() -> None:
    async def exercise_provider() -> None:
        provider = FakeProvider(response_text="Generated answer", chunk_size=4)
        request = GenerationRequest(model="fake-model", prompt="Generate")

        response = await provider.generate(request)
        chunks = [chunk async for chunk in provider.stream(request)]
        health = await provider.health_check()
        models = await provider.list_models()
        model_info = await provider.get_model_info("fake-model")

        assert response.text == "Generated answer"
        assert response.provider_name == "fake"
        assert response.model == "fake-model"
        assert response.usage is None
        assert response.duration_seconds >= 0
        assert "".join(chunk.text for chunk in chunks) == response.text
        assert chunks[-1].finish_reason == "stop"
        assert health.available is True
        assert len(models) == 1
        assert model_info.id == "fake-model"

    asyncio.run(exercise_provider())


def test_fake_provider_reports_unknown_models() -> None:
    async def generate_unknown_model() -> None:
        provider = FakeProvider()
        request = GenerationRequest(model="unknown-model", prompt="Generate")

        with pytest.raises(ModelNotFoundError, match="not available") as exc_info:
            await provider.generate(request)

        assert exc_info.value.provider_name == "fake"
        assert exc_info.value.model == "unknown-model"

    asyncio.run(generate_unknown_model())


def test_fake_provider_rejects_invalid_chunk_size() -> None:
    with pytest.raises(ValueError, match="chunk_size"):
        FakeProvider(chunk_size=0)


def test_stream_is_an_async_iterator_without_eager_collection() -> None:
    provider = FakeProvider(response_text="streamed")
    stream = provider.stream(GenerationRequest(model="fake-model", prompt="Generate"))

    assert hasattr(stream, "__aiter__")
    assert not inspect.isawaitable(stream)
