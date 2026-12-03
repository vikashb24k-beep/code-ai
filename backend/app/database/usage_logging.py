"""Provider decorator that persists generation attempts without prompt content."""

from __future__ import annotations

import asyncio
import inspect
import re
import time
from collections.abc import AsyncIterator

from backend.app.database.repositories import UsageRepository
from backend.app.database.schemas import UsageRecordCreate
from backend.providers.base import BaseLLMProvider
from backend.providers.schemas import (
    GenerationRequest,
    GenerationResponse,
    ModelInfo,
    ProviderHealth,
    StreamChunk,
    TokenUsage,
)


class UsageLoggingProvider(BaseLLMProvider):
    """Delegate provider operations and persist each generation exactly once."""

    def __init__(
        self,
        provider: BaseLLMProvider,
        usage_repository: UsageRepository,
        *,
        task_type: str = "generation",
    ) -> None:
        normalized_task_type = task_type.strip()
        if not normalized_task_type:
            raise ValueError("Task type must not be empty or whitespace.")
        self._provider = provider
        self._usage_repository = usage_repository
        self._task_type = normalized_task_type

    @property
    def name(self) -> str:
        return self._provider.name

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        record = self._usage_repository.create_usage_record(
            UsageRecordCreate(
                provider=self.name,
                model=request.model,
                task_type=self._task_type,
            )
        )
        started = time.perf_counter()
        try:
            response = await self._provider.generate(request)
        except asyncio.CancelledError:
            self._finalize(
                record.id,
                model=request.model,
                usage=None,
                latency=time.perf_counter() - started,
                success=False,
                error="CancelledError: generation cancelled",
            )
            raise
        except Exception as exc:
            self._finalize(
                record.id,
                model=request.model,
                usage=None,
                latency=time.perf_counter() - started,
                success=False,
                error=self._safe_error(exc, "generation"),
            )
            raise

        self._finalize(
            record.id,
            model=response.model,
            usage=response.usage,
            latency=time.perf_counter() - started,
            success=True,
            error=None,
        )
        return response

    def stream(self, request: GenerationRequest) -> AsyncIterator[StreamChunk]:
        return self._stream(request)

    async def _stream(self, request: GenerationRequest) -> AsyncIterator[StreamChunk]:
        record = self._usage_repository.create_usage_record(
            UsageRecordCreate(
                provider=self.name,
                model=request.model,
                task_type=self._task_type,
            )
        )
        started = time.perf_counter()
        stream = self._provider.stream(request)
        model = request.model
        usage: TokenUsage | None = None
        completed = False
        finalized = False
        try:
            try:
                async for chunk in stream:
                    model = chunk.model
                    if chunk.usage is not None:
                        usage = chunk.usage
                    yield chunk
            except asyncio.CancelledError:
                self._finalize(
                    record.id,
                    model=model,
                    usage=usage,
                    latency=time.perf_counter() - started,
                    success=False,
                    error="CancelledError: stream cancelled",
                )
                finalized = True
                raise
            except Exception as exc:
                self._finalize(
                    record.id,
                    model=model,
                    usage=usage,
                    latency=time.perf_counter() - started,
                    success=False,
                    error=self._safe_error(exc, "stream"),
                )
                finalized = True
                raise
            else:
                completed = True
        finally:
            try:
                await self._close_stream(stream)
            except asyncio.CancelledError:
                if not finalized:
                    self._finalize(
                        record.id,
                        model=model,
                        usage=usage,
                        latency=time.perf_counter() - started,
                        success=False,
                        error="CancelledError: stream cancelled",
                    )
                    finalized = True
                raise
            except Exception as exc:
                if not finalized:
                    self._finalize(
                        record.id,
                        model=model,
                        usage=usage,
                        latency=time.perf_counter() - started,
                        success=False,
                        error=self._safe_error(exc, "stream cleanup"),
                    )
                    finalized = True
                raise
            finally:
                if not completed and not finalized:
                    self._finalize(
                        record.id,
                        model=model,
                        usage=usage,
                        latency=time.perf_counter() - started,
                        success=False,
                        error="StreamClosed: stream closed before completion",
                    )
        self._finalize(
            record.id,
            model=model,
            usage=usage,
            latency=time.perf_counter() - started,
            success=True,
            error=None,
        )
        finalized = True

    @staticmethod
    async def _close_stream(stream: AsyncIterator[StreamChunk]) -> None:
        close = getattr(stream, "aclose", None)
        if callable(close):
            result = close()
            if inspect.isawaitable(result):
                await result

    def _finalize(
        self,
        record_id: int,
        *,
        model: str | None,
        usage: TokenUsage | None,
        latency: float,
        success: bool,
        error: str | None,
    ) -> None:
        self._usage_repository.update_usage_record(
            record_id,
            model=model,
            input_tokens=usage.input_tokens if usage is not None else None,
            output_tokens=usage.output_tokens if usage is not None else None,
            latency=max(0.0, latency),
            success=success,
            error=error,
        )

    @staticmethod
    def _safe_error(error: Exception, operation: str) -> str:
        error_name = type(error).__name__
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,79}", error_name):
            error_name = "ProviderError"
        return f"{error_name}: {operation} failed"

    async def health_check(self) -> ProviderHealth:
        return await self._provider.health_check()

    async def list_models(self) -> list[ModelInfo]:
        return await self._provider.list_models()

    async def get_model_info(self, model: str) -> ModelInfo:
        return await self._provider.get_model_info(model)

    async def aclose(self) -> None:
        await self._provider.aclose()
