from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

import pytest
from sqlalchemy import URL

from backend.app.database import (
    Base,
    Database,
    UsageLoggingProvider,
    UsageRepository,
)
from backend.providers import (
    BaseLLMProvider,
    GenerationRequest,
    GenerationResponse,
    ModelInfo,
    ProviderHealth,
    ProviderTimeoutError,
    StreamChunk,
    TokenUsage,
)


class StubProvider(BaseLLMProvider):
    def __init__(
        self,
        *,
        generation_error: Exception | None = None,
        stream_error: Exception | None = None,
        stream_wait: asyncio.Event | None = None,
        include_stream_usage: bool = True,
    ) -> None:
        self.generation_error = generation_error
        self.stream_error = stream_error
        self.stream_wait = stream_wait
        self.include_stream_usage = include_stream_usage
        self.stream_closed = False
        self.generation_started: asyncio.Event | None = None

    @property
    def name(self) -> str:
        return "stub"

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        if self.generation_started is not None:
            self.generation_started.set()
            await asyncio.Event().wait()
        if self.generation_error is not None:
            raise self.generation_error
        return GenerationResponse(
            text="safe output",
            provider_name=self.name,
            model=request.model or "resolved-model",
            usage=TokenUsage(input_tokens=10, output_tokens=4),
            duration_seconds=0.05,
        )

    async def _chunks(self, request: GenerationRequest) -> AsyncIterator[StreamChunk]:
        try:
            yield StreamChunk(
                text="first",
                provider_name=self.name,
                model=request.model or "stream-model",
            )
            if self.stream_error is not None:
                raise self.stream_error
            if self.stream_wait is not None:
                await self.stream_wait.wait()
            yield StreamChunk(
                text="second",
                provider_name=self.name,
                model=request.model or "stream-model",
                finish_reason="stop",
                usage=(
                    TokenUsage(input_tokens=8, output_tokens=3)
                    if self.include_stream_usage
                    else None
                ),
            )
        finally:
            self.stream_closed = True

    def stream(self, request: GenerationRequest) -> AsyncIterator[StreamChunk]:
        return self._chunks(request)

    async def health_check(self) -> ProviderHealth:
        return ProviderHealth(provider_name=self.name, available=True)

    async def list_models(self) -> list[ModelInfo]:
        return []

    async def get_model_info(self, model: str) -> ModelInfo:
        return ModelInfo(id=model)


@pytest.fixture
def database(tmp_path) -> Database:
    db = Database(URL.create("sqlite", database=str(tmp_path / "usage-test.db")))
    Base.metadata.create_all(db.engine)
    yield db
    db.dispose()


def _request() -> GenerationRequest:
    return GenerationRequest(model="test-model", prompt="private prompt content")


def test_successful_generation_records_usage_once(database: Database) -> None:
    repository = UsageRepository(database)
    provider = UsageLoggingProvider(StubProvider(), repository, task_type="editing")

    response = asyncio.run(provider.generate(_request()))
    records = repository.list_usage_records()

    assert response.text == "safe output"
    assert len(records) == 1
    assert records[0].provider == "stub"
    assert records[0].model == "test-model"
    assert records[0].task_type == "editing"
    assert records[0].input_tokens == 10
    assert records[0].output_tokens == 4
    assert records[0].latency is not None
    assert records[0].success is True
    assert records[0].error is None
    assert "private prompt content" not in repr(records[0])


@pytest.mark.parametrize(
    ("failure", "label"),
    [
        (ProviderTimeoutError("timeout with secret prompt"), "ProviderTimeoutError"),
        (RuntimeError("Authorization: Bearer private-token"), "RuntimeError"),
    ],
)
def test_failed_generation_records_sanitized_error(
    database: Database,
    failure: Exception,
    label: str,
) -> None:
    repository = UsageRepository(database)
    provider = UsageLoggingProvider(StubProvider(generation_error=failure), repository)

    with pytest.raises(type(failure)):
        asyncio.run(provider.generate(_request()))

    records = repository.list_usage_records()
    assert len(records) == 1
    assert records[0].success is False
    assert label in records[0].error
    assert "private-token" not in records[0].error
    assert "secret prompt" not in records[0].error
    assert records[0].input_tokens is None
    assert records[0].output_tokens is None


def test_cancelled_generation_is_recorded(database: Database) -> None:
    async def run() -> None:
        provider_impl = StubProvider()
        provider_impl.generation_started = asyncio.Event()
        provider = UsageLoggingProvider(provider_impl, UsageRepository(database))
        task = asyncio.create_task(provider.generate(_request()))
        await provider_impl.generation_started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(run())
    records = UsageRepository(database).list_usage_records()
    assert len(records) == 1
    assert records[0].success is False
    assert records[0].error == "CancelledError: generation cancelled"


def test_stream_logs_completion_and_usage_exactly_once(database: Database) -> None:
    repository = UsageRepository(database)
    provider_impl = StubProvider()
    provider = UsageLoggingProvider(provider_impl, repository)

    async def run() -> list[StreamChunk]:
        return [chunk async for chunk in provider.stream(_request())]

    chunks = asyncio.run(run())
    records = repository.list_usage_records()

    assert [chunk.text for chunk in chunks] == ["first", "second"]
    assert len(records) == 1
    assert records[0].success is True
    assert records[0].input_tokens == 8
    assert records[0].output_tokens == 3
    assert records[0].model == "test-model"
    assert provider_impl.stream_closed is True


def test_interrupted_stream_records_failure_and_sanitizes_error(database: Database) -> None:
    repository = UsageRepository(database)
    provider_impl = StubProvider(stream_error=RuntimeError("prompt and bearer private-token"))
    provider = UsageLoggingProvider(provider_impl, repository)

    async def run() -> None:
        async for _ in provider.stream(_request()):
            pass

    with pytest.raises(RuntimeError):
        asyncio.run(run())

    records = repository.list_usage_records()
    assert len(records) == 1
    assert records[0].success is False
    assert records[0].error == "RuntimeError: stream failed"
    assert "private-token" not in records[0].error
    assert provider_impl.stream_closed is True


def test_early_stream_close_records_one_failure_and_closes_provider_stream(
    database: Database,
) -> None:
    repository = UsageRepository(database)
    provider_impl = StubProvider(stream_wait=asyncio.Event())
    provider = UsageLoggingProvider(provider_impl, repository)

    async def run() -> None:
        stream = provider.stream(_request())
        first = await anext(stream)
        assert first.text == "first"
        await stream.aclose()

    asyncio.run(run())
    records = repository.list_usage_records()

    assert len(records) == 1
    assert records[0].success is False
    assert records[0].error == "StreamClosed: stream closed before completion"
    assert provider_impl.stream_closed is True


def test_stream_token_counts_remain_unknown_when_not_reported(database: Database) -> None:
    repository = UsageRepository(database)
    provider_impl = StubProvider(include_stream_usage=False)
    provider = UsageLoggingProvider(provider_impl, repository)

    async def run() -> None:
        async for _ in provider.stream(_request()):
            pass

    asyncio.run(run())
    records = repository.list_usage_records()

    assert records[0].input_tokens is None
    assert records[0].output_tokens is None
