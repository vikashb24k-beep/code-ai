"""Provider-independent interfaces and schemas for language models."""

from backend.providers.base import BaseLLMProvider
from backend.providers.exceptions import (
    GenerationError,
    ModelNotFoundError,
    ProviderConfigurationError,
    ProviderError,
    ProviderNotFoundError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from backend.providers.fake import FakeProvider
from backend.providers.ollama import OllamaProvider, register_ollama_provider
from backend.providers.registry import ProviderRegistry
from backend.providers.schemas import (
    ChatMessage,
    GenerationRequest,
    GenerationResponse,
    ModelInfo,
    ProviderHealth,
    StreamChunk,
    TokenUsage,
)

__all__ = [
    "BaseLLMProvider",
    "ChatMessage",
    "FakeProvider",
    "GenerationError",
    "GenerationRequest",
    "GenerationResponse",
    "ModelInfo",
    "ModelNotFoundError",
    "OllamaProvider",
    "ProviderConfigurationError",
    "ProviderError",
    "ProviderHealth",
    "ProviderNotFoundError",
    "ProviderRegistry",
    "ProviderTimeoutError",
    "ProviderUnavailableError",
    "StreamChunk",
    "TokenUsage",
    "register_ollama_provider",
]
