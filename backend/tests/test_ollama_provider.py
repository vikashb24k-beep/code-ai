"""Mocked HTTP tests for the Ollama provider and application registration."""

from __future__ import annotations

import asyncio
import json
import os
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app
from backend.providers import (
    GenerationError,
    GenerationRequest,
    ModelNotFoundError,
    OllamaProvider,
    ProviderConfigurationError,
    ProviderRegistry,
    ProviderTimeoutError,
    ProviderUnavailableError,
    register_ollama_provider,
)

TransportHandler = Callable[[httpx.Request], httpx.Response]


class TrackingByteStream(httpx.AsyncByteStream):
    """Mock stream that records closure and can split JSON at arbitrary bytes."""

    def __init__(self, chunks: list[bytes]) -> None:
        self.chunks = chunks
        self.closed = False

    async def __aiter__(self):
        for chunk in self.chunks:
            yield chunk

    async def aclose(self) -> None:
        self.closed = True


def _client(
    handler: TransportHandler,
    base_url: str = "http://localhost:11434",
) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=base_url,
        transport=httpx.MockTransport(handler),
    )


def _json_response(payload: dict[str, Any], status_code: int = 200) -> httpx.Response:
    return httpx.Response(status_code, json=payload)


def test_provider_initialization_and_default_configuration() -> None:
    settings = Settings()
    provider = OllamaProvider(settings)

    assert provider.name == "ollama"
    assert provider.base_url == "http://localhost:11434"
    assert settings.ollama_connection_timeout_seconds == 5.0
    assert settings.ollama_generation_timeout_seconds == 120.0
    assert settings.ollama_default_temperature == 0.7
    assert settings.ollama_default_max_tokens is None
    assert settings.ollama_default_model is None


def test_provider_accepts_custom_base_url() -> None:
    provider = OllamaProvider(Settings(ollama_base_url="http://127.0.0.1:11435/"))

    assert provider.base_url == "http://127.0.0.1:11435"


@pytest.mark.parametrize(
    "base_url",
    [
        "ftp://localhost:11434",
        "not-a-url",
        "http://user:password@localhost:11434",
        "http://localhost:11434?token=secret",
    ],
)
def test_provider_rejects_invalid_or_credential_bearing_base_urls(base_url: str) -> None:
    with pytest.raises(ProviderConfigurationError) as exc_info:
        OllamaProvider(Settings(ollama_base_url=base_url))

    assert "secret" not in str(exc_info.value)


def test_health_check_reports_available_server() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/api/tags"
        return _json_response({"models": []})

    async def check() -> None:
        async with _client(handler) as client:
            health = await OllamaProvider(Settings(), client=client).health_check()
        assert health.provider_name == "ollama"
        assert health.available is True
        assert health.response_time_seconds is not None
        assert health.error_message is None

    asyncio.run(check())


def test_health_check_handles_connection_failure_without_leaking_error_text() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Authorization: Bearer test-secret")

    async def check() -> None:
        async with _client(handler) as client:
            health = await OllamaProvider(Settings(), client=client).health_check()
        assert health.available is False
        assert health.error_message is not None
        assert "test-secret" not in health.error_message
        assert "unavailable" in health.error_message

    asyncio.run(check())


def test_health_check_handles_timeout_and_invalid_response() -> None:
    def timeout_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("private transport detail")

    def invalid_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not-json")

    async def check() -> None:
        async with _client(timeout_handler) as client:
            timeout_health = await OllamaProvider(Settings(), client=client).health_check()
        async with _client(invalid_handler) as client:
            invalid_health = await OllamaProvider(Settings(), client=client).health_check()

        assert timeout_health.available is False
        assert "timed out" in (timeout_health.error_message or "")
        assert invalid_health.available is False
        assert "invalid JSON" in (invalid_health.error_message or "")

    asyncio.run(check())


def test_list_models_extracts_available_metadata() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return _json_response(
            {
                "models": [
                    {
                        "name": "qwen2.5-coder:7b",
                        "model": "qwen2.5-coder:7b",
                        "size": 4_700_000_000,
                        "digest": "abc123",
                        "modified_at": "2026-01-01T00:00:00Z",
                        "details": {
                            "format": "gguf",
                            "family": "qwen2",
                            "families": ["qwen2"],
                            "parameter_size": "7.6B",
                            "quantization_level": "Q4_K_M",
                        },
                    }
                ]
            }
        )

    async def check() -> None:
        async with _client(handler) as client:
            models = await OllamaProvider(Settings(), client=client).list_models()

        assert len(models) == 1
        model = models[0]
        assert model.id == "qwen2.5-coder:7b"
        assert model.display_name == model.id
        assert model.is_local is True
        assert model.context_length is None
        assert model.capabilities is None
        assert model.metadata == {
            "size_bytes": 4_700_000_000,
            "format": "gguf",
            "family": "qwen2",
            "families": ["qwen2"],
            "parameter_size": "7.6B",
            "quantization_level": "Q4_K_M",
            "digest": "abc123",
            "modified_at": "2026-01-01T00:00:00Z",
        }

    asyncio.run(check())


def test_list_models_accepts_empty_list() -> None:
    async def check() -> None:
        async with _client(lambda _request: _json_response({"models": []})) as client:
            models = await OllamaProvider(Settings(), client=client).list_models()
        assert models == []

    asyncio.run(check())


def test_get_model_info_extracts_context_and_details() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/api/show"
        assert json.loads(request.content) == {"model": "model-a"}
        return _json_response(
            {
                "details": {
                    "format": "gguf",
                    "family": "llama",
                    "parameter_size": "8B",
                    "quantization_level": "Q4_K_M",
                },
                "model_info": {
                    "general.name": "Model A",
                    "llama.context_length": 8192,
                    "general.architecture": "llama",
                },
            }
        )

    async def check() -> None:
        async with _client(handler) as client:
            info = await OllamaProvider(Settings(), client=client).get_model_info("model-a")

        assert info.id == "model-a"
        assert info.display_name == "Model A"
        assert info.context_length == 8192
        assert info.is_local is True
        assert info.metadata == {
            "format": "gguf",
            "family": "llama",
            "parameter_size": "8B",
            "quantization_level": "Q4_K_M",
            "general.architecture": "llama",
        }

    asyncio.run(check())


def test_get_model_info_maps_unknown_model() -> None:
    async def check() -> None:
        async with _client(
            lambda _request: httpx.Response(404, json={"error": "private server detail"})
        ) as client:
            with pytest.raises(ModelNotFoundError, match="was not found") as exc_info:
                await OllamaProvider(Settings(), client=client).get_model_info("missing")
        assert "private server detail" not in str(exc_info.value)
        assert exc_info.value.model == "missing"

    asyncio.run(check())


def test_generation_converts_messages_options_usage_and_duration() -> None:
    request_payload: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        request_payload.update(json.loads(request.content))
        return _json_response(
            {
                "model": "configured-model",
                "created_at": "2026-01-01T00:00:00Z",
                "message": {"role": "assistant", "content": "Generated text"},
                "done": True,
                "done_reason": "stop",
                "total_duration": 2_500_000_000,
                "prompt_eval_count": 17,
                "eval_count": 8,
            }
        )

    settings = Settings(
        ollama_default_model="configured-model",
        ollama_default_temperature=0.25,
        ollama_default_max_tokens=256,
    )
    generation_request = GenerationRequest(
        prompt="Question",
        system_prompt="System instruction",
        messages=[],
    )

    async def check() -> None:
        async with _client(handler) as client:
            response = await OllamaProvider(settings, client=client).generate(generation_request)

        assert request_payload == {
            "model": "configured-model",
            "messages": [
                {"role": "system", "content": "System instruction"},
                {"role": "user", "content": "Question"},
            ],
            "stream": False,
            "options": {"temperature": 0.25, "num_predict": 256},
        }
        assert response.text == "Generated text"
        assert response.model == "configured-model"
        assert response.usage is not None
        assert response.usage.input_tokens == 17
        assert response.usage.output_tokens == 8
        assert response.duration_seconds == 2.5
        assert response.finish_reason == "stop"
        assert response.metadata["created_at"] == "2026-01-01T00:00:00Z"

    asyncio.run(check())


def test_generation_uses_explicit_parameters_and_chat_messages() -> None:
    request_payload: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        request_payload.update(json.loads(request.content))
        return _json_response({"message": {"content": "ok"}})

    async def check() -> None:
        request = GenerationRequest(
            model="model-a",
            messages=[
                {"role": "system", "content": "Rules"},
                {"role": "user", "content": "Hi"},
                {"role": "assistant", "content": "Hello"},
            ],
            temperature=0.9,
            max_tokens=32,
        )
        async with _client(handler) as client:
            response = await OllamaProvider(
                Settings(ollama_default_temperature=0.1, ollama_default_max_tokens=4),
                client=client,
            ).generate(request)

        assert request_payload["messages"] == [
            {"role": "system", "content": "Rules"},
            {"role": "user", "content": "Hi"},
            {"role": "assistant", "content": "Hello"},
        ]
        assert request_payload["options"] == {"temperature": 0.9, "num_predict": 32}
        assert response.text == "ok"
        assert response.usage is None

    asyncio.run(check())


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
def test_generation_passes_structured_output_format_to_ollama(
    response_format: str | dict[str, object],
) -> None:
    request_payload: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        request_payload.update(json.loads(request.content))
        return _json_response({"message": {"content": '{"answer":"ok"}'}})

    async def check() -> None:
        request = GenerationRequest(
            model="model-a",
            prompt="Return JSON",
            response_format=response_format,
        )
        async with _client(handler) as client:
            result = await OllamaProvider(Settings(), client=client).generate(request)

        assert request_payload["format"] == response_format
        assert result.text == '{"answer":"ok"}'

    asyncio.run(check())


def test_generation_requires_a_model_when_no_default_is_configured() -> None:
    async def check() -> None:
        provider = OllamaProvider(Settings())
        with pytest.raises(ProviderConfigurationError, match="Specify a model"):
            await provider.generate(GenerationRequest(prompt="Hello"))

    asyncio.run(check())


def test_generation_maps_timeout_and_malformed_response() -> None:
    def timeout_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("private timeout detail")

    def malformed_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"{")

    async def check() -> None:
        request = GenerationRequest(model="model-a", prompt="Hello")
        async with _client(timeout_handler) as client:
            with pytest.raises(ProviderTimeoutError, match="timed out") as exc_info:
                await OllamaProvider(Settings(), client=client).generate(request)
        assert "private timeout detail" not in str(exc_info.value)

        async with _client(malformed_handler) as client:
            with pytest.raises(GenerationError, match="invalid JSON"):
                await OllamaProvider(Settings(), client=client).generate(request)

    asyncio.run(check())


def _ndjson_chunks(events: list[dict[str, Any]]) -> list[bytes]:
    content = b"".join(json.dumps(event).encode("utf-8") + b"\n" for event in events)
    return [content[index : index + 7] for index in range(0, len(content), 7)]


def test_stream_yields_incremental_chunks_and_closes_response() -> None:
    stream = TrackingByteStream(
        _ndjson_chunks(
            [
                {
                    "message": {"role": "assistant", "content": "Hello "},
                    "done": False,
                },
                {
                    "message": {"role": "assistant", "content": "world"},
                    "done": False,
                },
                {
                    "message": {"role": "assistant", "content": ""},
                    "done": True,
                    "done_reason": "stop",
                    "prompt_eval_count": 4,
                    "eval_count": 2,
                },
            ]
        )
    )

    def handler(request: httpx.Request) -> httpx.Response:
        request_payload = json.loads(request.content)
        assert request_payload["model"] == "model-a"
        assert request_payload["stream"] is True
        return httpx.Response(200, stream=stream)

    async def check() -> None:
        async with _client(handler) as client:
            provider = OllamaProvider(Settings(), client=client)
            chunks = [
                chunk
                async for chunk in provider.stream(
                    GenerationRequest(model="model-a", prompt="Say hello")
                )
            ]

        assert [chunk.text for chunk in chunks] == ["Hello ", "world", ""]
        assert chunks[-1].finish_reason == "stop"
        assert chunks[-1].usage is not None
        assert chunks[-1].usage.input_tokens == 4
        assert stream.closed is True

    asyncio.run(check())


def test_stream_keeps_thinking_separate_from_response_content() -> None:
    stream = TrackingByteStream(
        _ndjson_chunks(
            [
                {"message": {"role": "assistant", "thinking": "private reasoning"}},
                {"message": {"role": "assistant", "content": "User-facing answer"}},
                {"message": {"role": "assistant", "content": ""}, "done": True},
            ]
        )
    )

    async def check() -> None:
        async with _client(lambda _request: httpx.Response(200, stream=stream)) as client:
            chunks = [
                chunk
                async for chunk in OllamaProvider(Settings(), client=client).stream(
                    GenerationRequest(model="model-a", prompt="Answer")
                )
            ]

        assert "".join(chunk.text for chunk in chunks) == "User-facing answer"
        assert all("private reasoning" not in chunk.text for chunk in chunks)

    asyncio.run(check())


def test_stream_passes_json_schema_to_ollama() -> None:
    schema = {"type": "object", "properties": {"answer": {"type": "string"}}}
    stream = TrackingByteStream(
        _ndjson_chunks(
            [
                {"message": {"role": "assistant", "content": '{"answer":'}},
                {"message": {"role": "assistant", "content": '"ok"}'}},
                {"message": {"role": "assistant", "content": ""}, "done": True},
            ]
        )
    )
    request_payload: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        request_payload.update(json.loads(request.content))
        return httpx.Response(200, stream=stream)

    async def check() -> None:
        async with _client(handler) as client:
            chunks = [
                chunk
                async for chunk in OllamaProvider(Settings(), client=client).stream(
                    GenerationRequest(
                        model="model-a",
                        prompt="Return JSON",
                        response_format=schema,
                    )
                )
            ]

        assert request_payload["format"] == schema
        assert request_payload["stream"] is True
        assert "".join(chunk.text for chunk in chunks) == '{"answer":"ok"}'
        assert stream.closed is True

    asyncio.run(check())


def test_stream_cancellation_closes_response() -> None:
    stream = TrackingByteStream(
        _ndjson_chunks(
            [
                {"message": {"role": "assistant", "content": "first"}, "done": False},
                {"message": {"role": "assistant", "content": "second"}, "done": False},
                {"message": {"role": "assistant", "content": ""}, "done": True},
            ]
        )
    )

    async def check() -> None:
        async with _client(lambda _request: httpx.Response(200, stream=stream)) as client:
            chunks = OllamaProvider(Settings(), client=client).stream(
                GenerationRequest(model="model-a", prompt="Generate")
            )
            first_chunk = await anext(chunks)
            assert first_chunk.text == "first"
            await chunks.aclose()

        assert stream.closed is True

    asyncio.run(check())


def test_stream_maps_malformed_json_and_closes_response() -> None:
    stream = TrackingByteStream([b'{"message":\nnot-json\n'])

    async def check() -> None:
        async with _client(lambda _request: httpx.Response(200, stream=stream)) as client:
            provider = OllamaProvider(Settings(), client=client)
            with pytest.raises(GenerationError, match="malformed streaming JSON"):
                async for _chunk in provider.stream(
                    GenerationRequest(model="model-a", prompt="Say hello")
                ):
                    pass
        assert stream.closed is True

    asyncio.run(check())


def test_stream_reports_interrupted_connection_and_closes_response() -> None:
    stream = TrackingByteStream(
        _ndjson_chunks([{"message": {"role": "assistant", "content": "partial"}, "done": False}])
    )

    async def check() -> None:
        async with _client(lambda _request: httpx.Response(200, stream=stream)) as client:
            provider = OllamaProvider(Settings(), client=client)
            with pytest.raises(ProviderUnavailableError, match="ended before"):
                async for _chunk in provider.stream(
                    GenerationRequest(model="model-a", prompt="Say hello")
                ):
                    pass
        assert stream.closed is True

    asyncio.run(check())


def test_stream_maps_timeout_and_closes_response() -> None:
    class TimeoutStream(TrackingByteStream):
        async def __aiter__(self):
            yield b'{"message":{"content":"partial"},"done":false}\n'
            raise httpx.ReadTimeout("private stream timeout")

    stream = TimeoutStream([])

    async def check() -> None:
        async with _client(lambda _request: httpx.Response(200, stream=stream)) as client:
            provider = OllamaProvider(Settings(), client=client)
            with pytest.raises(ProviderTimeoutError, match="timed out") as exc_info:
                async for _chunk in provider.stream(
                    GenerationRequest(model="model-a", prompt="Say hello")
                ):
                    pass
        assert "private stream timeout" not in str(exc_info.value)
        assert stream.closed is True

    asyncio.run(check())


@pytest.mark.integration
def test_live_ollama_streaming_when_explicitly_enabled() -> None:
    if os.environ.get("CODE_AI_RUN_OLLAMA_INTEGRATION") != "1":
        pytest.skip("Set CODE_AI_RUN_OLLAMA_INTEGRATION=1 to contact local Ollama.")

    settings = Settings()
    model = settings.ollama_default_model
    if not model:
        pytest.fail("Set CODE_AI_OLLAMA_DEFAULT_MODEL to an installed local model.")

    async def check() -> None:
        provider = OllamaProvider(settings)
        try:
            available_models = await provider.list_models()
            assert any(item.id == model for item in available_models)

            chunks = [
                chunk
                async for chunk in provider.stream(
                    GenerationRequest(
                        model=model,
                        prompt="Reply with one short greeting.",
                        max_tokens=512,
                    )
                )
            ]

            assert chunks
            assert any(chunk.text for chunk in chunks)
            assert all(chunk.model == model for chunk in chunks)
        finally:
            await provider.aclose()

    asyncio.run(check())


def test_registered_ollama_provider_does_not_make_a_request() -> None:
    registry = ProviderRegistry()
    provider = register_ollama_provider(registry, Settings())

    assert registry.get("ollama") is provider
    assert registry.list_providers() == ["ollama"]
    assert provider._client is None

    with pytest.raises(ProviderConfigurationError, match="already registered"):
        register_ollama_provider(registry, Settings())


def test_application_starts_and_health_works_without_ollama() -> None:
    app = create_app(
        Settings(
            environment="test",
            log_level="WARNING",
            ollama_base_url="http://127.0.0.1:1",
        )
    )

    with TestClient(app) as client:
        response = client.get("/api/v1/health")
        assert app.state.provider_registry.is_registered("ollama")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_registry_closes_provider_owned_http_client(monkeypatch: pytest.MonkeyPatch) -> None:
    mock_client = _client(lambda _request: _json_response({"models": []}))
    monkeypatch.setattr(
        "backend.providers.ollama.httpx.AsyncClient",
        lambda **_kwargs: mock_client,
    )
    provider = OllamaProvider(Settings())
    registry = ProviderRegistry()
    registry.register(provider)

    async def close() -> None:
        await provider.list_models()
        await registry.aclose()

    asyncio.run(close())

    assert mock_client.is_closed is True
