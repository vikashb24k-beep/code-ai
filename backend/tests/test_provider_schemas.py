"""Tests for provider-independent request and response schemas."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.providers.schemas import (
    ChatMessage,
    GenerationRequest,
    GenerationResponse,
    ModelInfo,
    ProviderHealth,
    StreamChunk,
    TokenUsage,
)


def test_generation_request_accepts_prompt_and_normalizes_messages() -> None:
    request = GenerationRequest(
        model="local-model",
        prompt="Explain this function",
        system_prompt="Be concise",
    )

    assert request.to_messages() == [
        ChatMessage(role="system", content="Be concise"),
        ChatMessage(role="user", content="Explain this function"),
    ]


def test_generation_request_accepts_messages_with_defaults() -> None:
    request = GenerationRequest(
        model="local-model",
        messages=[ChatMessage(role="user", content="Hello")],
    )

    assert request.temperature == 0.7
    assert request.max_tokens is None
    assert request.timeout_seconds is None
    assert request.to_messages() == [ChatMessage(role="user", content="Hello")]


@pytest.mark.parametrize(
    "response_format",
    [
        "json",
        {
            "type": "object",
            "properties": {"answer": {"type": "string"}},
            "required": ["answer"],
        },
    ],
)
def test_generation_request_accepts_structured_response_format(
    response_format: str | dict[str, object],
) -> None:
    request = GenerationRequest(
        model="local-model",
        prompt="Return a structured answer",
        response_format=response_format,
    )

    assert request.response_format == response_format


@pytest.mark.parametrize(
    "payload",
    [
        {"model": "m"},
        {"model": "m", "prompt": " ", "messages": []},
        {
            "model": "m",
            "prompt": "prompt",
            "messages": [{"role": "user", "content": "message"}],
        },
        {"model": "", "prompt": "prompt"},
        {"model": "m", "prompt": "prompt", "temperature": 2.1},
        {"model": "m", "prompt": "prompt", "max_tokens": 0},
        {"model": "m", "prompt": "prompt", "timeout_seconds": 0},
        {"model": "m", "prompt": "prompt", "response_format": 17},
        {"model": "m", "messages": [{"role": "invalid", "content": "text"}]},
    ],
)
def test_generation_request_rejects_invalid_input(payload: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        GenerationRequest.model_validate(payload)


def test_response_schemas_accept_optional_metadata_and_unknown_usage() -> None:
    response = GenerationResponse(
        text="answer",
        provider_name="test",
        model="model-a",
        duration_seconds=0.25,
    )
    chunk = StreamChunk(text="an", provider_name="test", model="model-a")
    model_info = ModelInfo(id="model-a")
    health = ProviderHealth(provider_name="test", available=False, error_message="offline")
    usage = TokenUsage(input_tokens=0, output_tokens=3)

    assert response.usage is None
    assert response.metadata == {}
    assert chunk.metadata == {}
    assert model_info.context_length is None
    assert model_info.capabilities is None
    assert model_info.is_local is None
    assert health.response_time_seconds is None
    assert usage.input_tokens == 0


def test_response_schemas_reject_invalid_values() -> None:
    with pytest.raises(ValidationError):
        TokenUsage(input_tokens=-1)
    with pytest.raises(ValidationError):
        ModelInfo(id="model-a", context_length=0)
    with pytest.raises(ValidationError):
        GenerationResponse(
            text="answer",
            provider_name="test",
            model="model-a",
            duration_seconds=-0.1,
        )
