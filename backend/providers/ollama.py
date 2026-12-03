"""Ollama implementation of the common LLM provider contract."""

from __future__ import annotations

import ipaddress
import json
import time
from collections.abc import AsyncIterator
from typing import Any
from urllib.parse import urlsplit

import httpx

from backend.app.config import Settings, get_settings
from backend.providers.base import BaseLLMProvider
from backend.providers.exceptions import (
    GenerationError,
    ModelNotFoundError,
    ProviderConfigurationError,
    ProviderError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from backend.providers.registry import ProviderRegistry
from backend.providers.schemas import (
    GenerationRequest,
    GenerationResponse,
    ModelInfo,
    ProviderHealth,
    StreamChunk,
    TokenUsage,
)

_MODEL_METADATA_KEYS = {
    "digest": "digest",
    "format": "format",
    "family": "family",
    "families": "families",
    "parameter_size": "parameter_size",
    "quantization_level": "quantization_level",
    "modified_at": "modified_at",
}
_RESPONSE_METADATA_KEYS = (
    "created_at",
    "done",
    "done_reason",
    "eval_duration",
    "load_duration",
    "prompt_eval_duration",
    "total_duration",
)


class OllamaProvider(BaseLLMProvider):
    """Communicate with an Ollama server using its HTTP API."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._base_url = self._validate_base_url(self._settings.ollama_base_url)
        self._client = client
        self._owns_client = client is None

    @property
    def name(self) -> str:
        return "ollama"

    @property
    def base_url(self) -> str:
        """Return the validated server URL without a trailing slash."""
        return self._base_url

    @staticmethod
    def _validate_base_url(value: str) -> str:
        try:
            parsed = urlsplit(value)
            if (
                parsed.scheme not in {"http", "https"}
                or not parsed.hostname
                or parsed.username is not None
                or parsed.password is not None
                or parsed.query
                or parsed.fragment
            ):
                raise ValueError
            httpx.URL(value)
        except (TypeError, ValueError, httpx.InvalidURL) as exc:
            raise ProviderConfigurationError(
                "Ollama base URL must be a valid HTTP(S) URL without embedded credentials."
            ) from exc
        return value.rstrip("/")

    def _http_client(self) -> httpx.AsyncClient:
        if self._client is None:
            try:
                self._client = httpx.AsyncClient(
                    base_url=self._base_url,
                    timeout=self._timeout(self._settings.ollama_connection_timeout_seconds),
                )
            except (TypeError, ValueError, httpx.InvalidURL) as exc:
                raise ProviderConfigurationError(
                    "Ollama HTTP client configuration is invalid."
                ) from exc
        return self._client

    def _timeout(self, timeout_seconds: float) -> httpx.Timeout:
        return httpx.Timeout(
            timeout=timeout_seconds,
            connect=self._settings.ollama_connection_timeout_seconds,
        )

    def _endpoint(self, path: str) -> str:
        return f"{self._base_url}{path}"

    @staticmethod
    def _map_transport_error(
        error: httpx.HTTPError,
        *,
        operation: str,
        model: str | None = None,
    ) -> ProviderError:
        context = {"provider_name": "ollama", "model": model}
        if isinstance(error, httpx.TimeoutException):
            return ProviderTimeoutError(f"Ollama {operation} request timed out.", **context)
        if isinstance(error, (httpx.InvalidURL, httpx.UnsupportedProtocol)):
            return ProviderConfigurationError("Ollama request URL is invalid.", **context)
        return ProviderUnavailableError(f"Ollama is unavailable during {operation}.", **context)

    @staticmethod
    def _check_response(
        response: httpx.Response,
        *,
        operation: str,
        model: str | None = None,
        generation: bool = False,
    ) -> None:
        if response.is_success:
            return
        if response.status_code == 404 and model is not None:
            raise ModelNotFoundError(
                f"Ollama model '{model}' was not found.",
                provider_name="ollama",
                model=model,
            )
        if response.status_code == 408:
            raise ProviderTimeoutError(
                f"Ollama {operation} request timed out.",
                provider_name="ollama",
                model=model,
            )
        if response.status_code >= 500 or response.status_code == 429:
            raise ProviderUnavailableError(
                f"Ollama returned HTTP {response.status_code} during {operation}.",
                provider_name="ollama",
                model=model,
            )
        error_type = GenerationError if generation else ProviderError
        raise error_type(
            f"Ollama rejected the {operation} request (HTTP {response.status_code}).",
            provider_name="ollama",
            model=model,
        )

    @staticmethod
    def _parse_json(
        response: httpx.Response,
        *,
        operation: str,
        model: str | None = None,
        generation: bool = False,
    ) -> dict[str, Any]:
        try:
            payload = response.json()
        except (ValueError, UnicodeDecodeError) as exc:
            error_type = GenerationError if generation else ProviderError
            raise error_type(
                f"Ollama returned invalid JSON during {operation}.",
                provider_name="ollama",
                model=model,
            ) from exc
        if not isinstance(payload, dict):
            error_type = GenerationError if generation else ProviderError
            raise error_type(
                f"Ollama returned an invalid response during {operation}.",
                provider_name="ollama",
                model=model,
            )
        return payload

    async def _request_json(
        self,
        method: str,
        path: str,
        *,
        operation: str,
        model: str | None = None,
        payload: dict[str, object] | None = None,
        timeout_seconds: float | None = None,
        generation: bool = False,
    ) -> dict[str, Any]:
        timeout = timeout_seconds or self._settings.ollama_connection_timeout_seconds
        try:
            response = await self._http_client().request(
                method,
                self._endpoint(path),
                json=payload,
                timeout=self._timeout(timeout),
            )
        except httpx.HTTPError as exc:
            raise self._map_transport_error(exc, operation=operation, model=model) from exc

        self._check_response(response, operation=operation, model=model, generation=generation)
        return self._parse_json(response, operation=operation, model=model, generation=generation)

    @staticmethod
    def _token_count(payload: dict[str, Any], key: str) -> int | None:
        value = payload.get(key)
        return value if type(value) is int and value >= 0 else None

    @classmethod
    def _usage(cls, payload: dict[str, Any]) -> TokenUsage | None:
        input_tokens = cls._token_count(payload, "prompt_eval_count")
        output_tokens = cls._token_count(payload, "eval_count")
        if input_tokens is None and output_tokens is None:
            return None
        return TokenUsage(input_tokens=input_tokens, output_tokens=output_tokens)

    @staticmethod
    def _metadata(payload: dict[str, Any], keys: tuple[str, ...]) -> dict[str, object]:
        return {key: payload[key] for key in keys if payload.get(key) is not None}

    @staticmethod
    def _reported_duration(payload: dict[str, Any], elapsed: float) -> float:
        total_nanoseconds = payload.get("total_duration")
        if type(total_nanoseconds) in {int, float} and total_nanoseconds >= 0:
            return total_nanoseconds / 1_000_000_000
        return elapsed

    def _model_for_request(self, request: GenerationRequest) -> str:
        model = request.model or self._settings.ollama_default_model
        if model is None or not model.strip():
            raise ProviderConfigurationError(
                "Specify a model or configure CODE_AI_OLLAMA_DEFAULT_MODEL.",
                provider_name=self.name,
            )
        return model

    def _generation_options(self, request: GenerationRequest) -> dict[str, object]:
        temperature = (
            request.temperature
            if "temperature" in request.model_fields_set
            else self._settings.ollama_default_temperature
        )
        max_tokens = (
            request.max_tokens
            if "max_tokens" in request.model_fields_set
            else self._settings.ollama_default_max_tokens
        )
        options: dict[str, object] = {"temperature": temperature}
        if max_tokens is not None:
            options["num_predict"] = max_tokens
        return options

    def _chat_payload(self, request: GenerationRequest, *, stream: bool) -> dict[str, object]:
        model = self._model_for_request(request)
        payload: dict[str, object] = {
            "model": model,
            "messages": [
                {"role": message.role, "content": message.content}
                for message in request.to_messages()
            ],
            "stream": stream,
            "options": self._generation_options(request),
        }
        if request.response_format is not None:
            payload["format"] = request.response_format
        return payload

    async def health_check(self) -> ProviderHealth:
        started = time.perf_counter()
        try:
            payload = await self._request_json("GET", "/api/tags", operation="health check")
            if not isinstance(payload.get("models"), list):
                raise ProviderUnavailableError(
                    "Ollama returned an invalid health response.", provider_name=self.name
                )
            return ProviderHealth(
                provider_name=self.name,
                available=True,
                response_time_seconds=time.perf_counter() - started,
            )
        except ProviderError as exc:
            return ProviderHealth(
                provider_name=self.name,
                available=False,
                error_message=str(exc),
                response_time_seconds=time.perf_counter() - started,
            )

    async def list_models(self) -> list[ModelInfo]:
        payload = await self._request_json("GET", "/api/tags", operation="model listing")
        models = payload.get("models")
        if not isinstance(models, list):
            raise ProviderError(
                "Ollama returned an invalid model list.",
                provider_name=self.name,
            )

        result: list[ModelInfo] = []
        for item in models:
            if not isinstance(item, dict):
                raise ProviderError(
                    "Ollama returned malformed model information.", provider_name=self.name
                )
            model_id = item.get("model") or item.get("name")
            if not isinstance(model_id, str) or not model_id.strip():
                raise ProviderError(
                    "Ollama returned model information without a model identifier.",
                    provider_name=self.name,
                )
            details = item.get("details")
            if not isinstance(details, dict):
                details = {}
            metadata = self._model_metadata(item, details)
            result.append(
                ModelInfo(
                    id=model_id,
                    display_name=model_id,
                    capabilities=None,
                    is_local=self._is_local_endpoint(),
                    metadata=metadata,
                )
            )
        return result

    async def get_model_info(self, model: str) -> ModelInfo:
        if not model.strip():
            raise ModelNotFoundError("Model identifier must not be empty.", provider_name=self.name)
        payload = await self._request_json(
            "POST",
            "/api/show",
            operation="model information",
            model=model,
            payload={"model": model},
        )
        details = payload.get("details")
        if not isinstance(details, dict):
            details = {}
        model_info = payload.get("model_info")
        if not isinstance(model_info, dict):
            model_info = {}
        metadata = self._model_metadata(payload, details)
        metadata.update(self._metadata(model_info, ("general.architecture",)))
        context_length = self._context_length(model_info)
        display_name = model_info.get("general.name")
        return ModelInfo(
            id=model,
            display_name=display_name if isinstance(display_name, str) else model,
            context_length=context_length,
            capabilities=None,
            is_local=self._is_local_endpoint(),
            metadata=metadata,
        )

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        model = self._model_for_request(request)
        timeout = (
            request.timeout_seconds
            if request.timeout_seconds is not None
            else self._settings.ollama_generation_timeout_seconds
        )
        started = time.perf_counter()
        payload = await self._request_json(
            "POST",
            "/api/chat",
            operation="generation",
            model=model,
            payload=self._chat_payload(request, stream=False),
            timeout_seconds=timeout,
            generation=True,
        )
        if payload.get("error"):
            raise GenerationError(
                "Ollama reported a generation error.",
                provider_name=self.name,
                model=model,
            )
        message = payload.get("message")
        if not isinstance(message, dict) or not isinstance(message.get("content"), str):
            raise GenerationError(
                "Ollama returned a malformed chat response.",
                provider_name=self.name,
                model=model,
            )

        elapsed = time.perf_counter() - started
        finish_reason = payload.get("done_reason")
        return GenerationResponse(
            text=message["content"],
            provider_name=self.name,
            model=model,
            usage=self._usage(payload),
            duration_seconds=self._reported_duration(payload, elapsed),
            finish_reason=finish_reason if isinstance(finish_reason, str) else None,
            metadata=self._metadata(payload, _RESPONSE_METADATA_KEYS),
        )

    async def stream(self, request: GenerationRequest) -> AsyncIterator[StreamChunk]:
        model = self._model_for_request(request)
        timeout = (
            request.timeout_seconds
            if request.timeout_seconds is not None
            else self._settings.ollama_generation_timeout_seconds
        )
        payload = self._chat_payload(request, stream=True)
        completed = False
        try:
            async with self._http_client().stream(
                "POST",
                self._endpoint("/api/chat"),
                json=payload,
                timeout=self._timeout(timeout),
            ) as response:
                self._check_response(
                    response, operation="streaming generation", model=model, generation=True
                )
                try:
                    async for line in response.aiter_lines():
                        if not line.strip():
                            continue
                        event = self._parse_stream_event(line, model)
                        message = event.get("message")
                        if not isinstance(message, dict):
                            raise GenerationError(
                                "Ollama returned a malformed streaming chunk.",
                                provider_name=self.name,
                                model=model,
                            )
                        thinking = message.get("thinking")
                        if "thinking" in message and not isinstance(thinking, str):
                            raise GenerationError(
                                "Ollama returned a malformed streaming chunk.",
                                provider_name=self.name,
                                model=model,
                            )
                        content = (
                            ""
                            if "content" not in message and isinstance(thinking, str)
                            else message.get("content")
                        )
                        if not isinstance(content, str):
                            raise GenerationError(
                                "Ollama returned a malformed streaming chunk.",
                                provider_name=self.name,
                                model=model,
                            )
                        done = event.get("done", False)
                        if not isinstance(done, bool):
                            raise GenerationError(
                                "Ollama returned an invalid stream completion marker.",
                                provider_name=self.name,
                                model=model,
                            )
                        if content or done:
                            finish_reason = event.get("done_reason")
                            yield StreamChunk(
                                text=content,
                                provider_name=self.name,
                                model=model,
                                finish_reason=(
                                    finish_reason if isinstance(finish_reason, str) else None
                                ),
                                usage=self._usage(event) if done else None,
                                metadata=self._metadata(event, _RESPONSE_METADATA_KEYS),
                            )
                        if done:
                            completed = True
                            break
                except UnicodeDecodeError as exc:
                    raise GenerationError(
                        "Ollama returned an invalid text stream.",
                        provider_name=self.name,
                        model=model,
                    ) from exc
            if not completed:
                raise ProviderUnavailableError(
                    "Ollama stream ended before generation completed.",
                    provider_name=self.name,
                    model=model,
                )
        except httpx.HTTPError as exc:
            raise self._map_transport_error(
                exc, operation="streaming generation", model=model
            ) from exc

    @staticmethod
    def _parse_stream_event(line: str, model: str) -> dict[str, Any]:
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise GenerationError(
                "Ollama returned malformed streaming JSON.",
                provider_name="ollama",
                model=model,
            ) from exc
        if not isinstance(event, dict):
            raise GenerationError(
                "Ollama returned an invalid streaming event.",
                provider_name="ollama",
                model=model,
            )
        if event.get("error"):
            raise GenerationError(
                "Ollama reported a streaming generation error.",
                provider_name="ollama",
                model=model,
            )
        return event

    @staticmethod
    def _model_metadata(item: dict[str, Any], details: dict[str, Any]) -> dict[str, object]:
        metadata: dict[str, object] = {}
        size = item.get("size")
        if type(size) is int and size >= 0:
            metadata["size_bytes"] = size
        metadata.update(OllamaProvider._metadata(details, tuple(_MODEL_METADATA_KEYS)))
        metadata.update(OllamaProvider._metadata(item, ("digest", "modified_at")))
        return metadata

    @staticmethod
    def _context_length(model_info: dict[str, Any]) -> int | None:
        for key, value in model_info.items():
            if key.endswith(".context_length") and type(value) is int and value > 0:
                return value
        return None

    def _is_local_endpoint(self) -> bool | None:
        hostname = urlsplit(self._base_url).hostname
        if hostname is None:
            return None
        if hostname.casefold() == "localhost":
            return True
        try:
            return ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            return None

    async def aclose(self) -> None:
        """Close the reusable HTTP client when this provider owns it."""
        if self._client is not None and self._owns_client:
            await self._client.aclose()
            self._client = None


def register_ollama_provider(
    registry: ProviderRegistry,
    settings: Settings | None = None,
) -> OllamaProvider:
    """Register Ollama without checking server availability or making a request."""
    provider = OllamaProvider(settings=settings)
    registry.register(provider)
    return provider
