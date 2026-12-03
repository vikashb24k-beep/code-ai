"""Provider-independent request, response, and model metadata schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

ResponseFormat = Literal["json"] | dict[str, object]


class ChatMessage(BaseModel):
    """A plain-text chat message."""

    role: Literal["system", "user", "assistant", "tool"]
    content: str


class GenerationRequest(BaseModel):
    """Common generation input accepted by every provider."""

    model: str | None = Field(default=None, min_length=1)
    prompt: str | None = None
    messages: list[ChatMessage] = Field(default_factory=list)
    system_prompt: str | None = None
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, gt=0)
    timeout_seconds: float | None = Field(default=None, gt=0.0)
    response_format: ResponseFormat | None = None

    @model_validator(mode="after")
    def _validate_input_source(self) -> GenerationRequest:
        if self.prompt is not None and not self.prompt.strip():
            raise ValueError("Prompt must not be empty or whitespace.")
        has_prompt = self.prompt is not None and bool(self.prompt.strip())
        has_messages = bool(self.messages)
        if has_prompt == has_messages:
            raise ValueError("Provide exactly one non-empty prompt or a non-empty messages list.")
        return self

    def to_messages(self) -> list[ChatMessage]:
        """Return the request as messages, including any system instruction."""
        messages = list(self.messages)
        if self.prompt is not None:
            messages = [ChatMessage(role="user", content=self.prompt)]
        if self.system_prompt is not None:
            messages.insert(0, ChatMessage(role="system", content=self.system_prompt))
        return messages


class TokenUsage(BaseModel):
    """Token counts when reported by a provider."""

    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)


class GenerationResponse(BaseModel):
    """Complete text generation result."""

    text: str
    provider_name: str = Field(min_length=1)
    model: str = Field(min_length=1)
    usage: TokenUsage | None = None
    duration_seconds: float = Field(ge=0.0)
    finish_reason: str | None = None
    metadata: dict[str, object] = Field(default_factory=dict)


class StreamChunk(BaseModel):
    """One increment of a streamed response; stream completion is iterator exhaustion."""

    text: str
    provider_name: str = Field(min_length=1)
    model: str = Field(min_length=1)
    finish_reason: str | None = None
    usage: TokenUsage | None = None
    metadata: dict[str, object] = Field(default_factory=dict)


class ModelInfo(BaseModel):
    """Model metadata that is known to a provider."""

    id: str = Field(min_length=1)
    display_name: str | None = None
    context_length: int | None = Field(default=None, gt=0)
    capabilities: list[str] | None = None
    is_local: bool | None = None
    metadata: dict[str, object] = Field(default_factory=dict)


class ProviderHealth(BaseModel):
    """Provider availability and optional health-check timing."""

    provider_name: str = Field(min_length=1)
    available: bool
    error_message: str | None = None
    response_time_seconds: float | None = Field(default=None, ge=0.0)
