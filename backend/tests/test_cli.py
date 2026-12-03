from __future__ import annotations

from collections.abc import AsyncIterator, Iterator

import pytest
from typer.testing import CliRunner

from backend.app.config import get_settings
from backend.app.config.user_config import user_config_path
from backend.app.database import Base, Database, UsageRepository
from backend.cli import app
from backend.providers import (
    BaseLLMProvider,
    GenerationRequest,
    GenerationResponse,
    ModelInfo,
    ProviderHealth,
    StreamChunk,
    TokenUsage,
)

runner = CliRunner()


class CLIStubProvider(BaseLLMProvider):
    models = [ModelInfo(id="coder:7b"), ModelInfo(id="reasoner:3b")]
    instances: list[CLIStubProvider] = []

    def __init__(self, settings: object) -> None:
        self.settings = settings
        self.requests: list[GenerationRequest] = []
        self.closed = False
        self.__class__.instances.append(self)

    @property
    def name(self) -> str:
        return "ollama"

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        return GenerationResponse(
            text="unused",
            provider_name=self.name,
            model=request.model or "coder:7b",
            duration_seconds=0.0,
        )

    def stream(self, request: GenerationRequest) -> AsyncIterator[StreamChunk]:
        self.requests.append(request)
        return self._stream(request)

    async def _stream(self, request: GenerationRequest) -> AsyncIterator[StreamChunk]:
        yield StreamChunk(
            text="generated response",
            provider_name=self.name,
            model=request.model or "coder:7b",
            finish_reason="stop",
            usage=TokenUsage(input_tokens=4, output_tokens=2),
        )

    async def health_check(self) -> ProviderHealth:
        return ProviderHealth(provider_name=self.name, available=True)

    async def list_models(self) -> list[ModelInfo]:
        return self.models

    async def get_model_info(self, model: str) -> ModelInfo:
        return ModelInfo(id=model)

    async def aclose(self) -> None:
        self.closed = True


@pytest.fixture(autouse=True)
def clear_settings_cache() -> Iterator[None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _set_cli_environment(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setattr("backend.app.config.user_config.sys.platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
    database_path = tmp_path / "code-ai-test.db"
    monkeypatch.setenv("CODE_AI_DATABASE_URL", f"sqlite:///{database_path.as_posix()}")
    for name in (
        "CODE_AI_OLLAMA_BASE_URL",
        "CODE_AI_OLLAMA_DEFAULT_MODEL",
        "CODE_AI_OLLAMA_CONNECTION_TIMEOUT_SECONDS",
        "CODE_AI_OLLAMA_GENERATION_TIMEOUT_SECONDS",
        "CODE_AI_OLLAMA_DEFAULT_TEMPERATURE",
        "CODE_AI_OLLAMA_DEFAULT_MAX_TOKENS",
    ):
        monkeypatch.delenv(name, raising=False)
    get_settings.cache_clear()


def test_config_set_and_show_use_user_config_directory(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    _set_cli_environment(monkeypatch, tmp_path)

    set_result = runner.invoke(app, ["config", "set", "default-model", "coder:7b"])
    get_settings.cache_clear()
    show_result = runner.invoke(app, ["config"])

    assert set_result.exit_code == 0
    assert show_result.exit_code == 0
    assert user_config_path().is_relative_to(tmp_path / "roaming")
    assert get_settings().ollama_default_model == "coder:7b"
    assert "default-model: coder:7b" in show_result.output


def test_config_rejects_credentials_and_masks_existing_secret_url(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    _set_cli_environment(monkeypatch, tmp_path)
    invalid_result = runner.invoke(
        app,
        ["config", "set", "ollama-base-url", "http://user:private@localhost:11434"],
    )

    monkeypatch.setenv("CODE_AI_OLLAMA_BASE_URL", "http://user:private@localhost:11434")
    get_settings.cache_clear()
    show_result = runner.invoke(app, ["config"])

    assert invalid_result.exit_code == 2
    assert "private" not in invalid_result.output
    assert show_result.exit_code == 0
    assert "private" not in show_result.output
    assert "[redacted URL]" in show_result.output


def test_models_list_displays_installed_models_and_closes_provider(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    _set_cli_environment(monkeypatch, tmp_path)
    CLIStubProvider.instances.clear()
    monkeypatch.setattr("backend.cli.OllamaProvider", CLIStubProvider)

    result = runner.invoke(app, ["models", "list"])

    assert result.exit_code == 0
    assert "coder:7b" in result.output
    assert "reasoner:3b" in result.output
    assert CLIStubProvider.instances[0].closed is True


def test_chat_streams_and_logs_using_interactively_selected_model(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    _set_cli_environment(monkeypatch, tmp_path)
    CLIStubProvider.instances.clear()
    monkeypatch.setattr("backend.cli.OllamaProvider", CLIStubProvider)
    settings = get_settings()
    database = Database.from_settings(settings)
    Base.metadata.create_all(database.engine)
    database.dispose()

    result = runner.invoke(app, ["chat"], input="2\nhello\n/exit\n")

    assert result.exit_code == 0
    assert "Select a model:" in result.output
    assert "generated response" in result.output
    assert CLIStubProvider.instances[0].requests[0].model == "reasoner:3b"
    assert CLIStubProvider.instances[0].requests[0].messages[0].content == "hello"
    assert CLIStubProvider.instances[0].closed is True

    usage_database = Database.from_settings(get_settings())
    try:
        records = UsageRepository(usage_database).list_usage_records()
        assert len(records) == 1
        assert records[0].model == "reasoner:3b"
        assert records[0].success is True
        assert records[0].input_tokens == 4
        assert records[0].output_tokens == 2
    finally:
        usage_database.dispose()


def test_chat_maps_ctrl_c_to_exit_130(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    _set_cli_environment(monkeypatch, tmp_path)

    def interrupt(coroutine) -> None:
        coroutine.close()
        raise KeyboardInterrupt

    monkeypatch.setattr("backend.cli.asyncio.run", interrupt)

    result = runner.invoke(app, ["chat", "--model", "coder:7b"])

    assert result.exit_code == 130
    assert "Chat cancelled." in result.output
