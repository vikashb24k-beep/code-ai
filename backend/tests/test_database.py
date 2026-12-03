from __future__ import annotations

from datetime import UTC

import pytest
from sqlalchemy import URL, inspect, text
from sqlalchemy.orm import object_session

from backend.app.config import Settings
from backend.app.database import (
    Base,
    Database,
    DuplicateRecordError,
    ModelCreate,
    ModelRepository,
    ModelUpdate,
    ProviderCreate,
    ProviderRepository,
    ProviderUpdate,
    RecordNotFoundError,
    UsageRecordCreate,
    UsageRepository,
    default_database_path,
    resolve_database_url,
)


@pytest.fixture
def database(tmp_path) -> Database:
    db = Database(URL.create("sqlite", database=str(tmp_path / "repository-test.db")))
    Base.metadata.create_all(db.engine)
    yield db
    db.dispose()


def _create_provider(repository: ProviderRepository) -> int:
    return repository.create_provider(
        ProviderCreate(
            name="ollama",
            provider_type="local",
            base_url="http://localhost:11434",
        )
    ).id


def test_default_database_path_uses_user_data_directory(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr("backend.app.database.config.sys.platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local-data"))

    path = default_database_path()

    assert path == tmp_path / "local-data" / "code-ai" / "code-ai.db"


def test_database_url_can_be_configured_and_does_not_create_database(tmp_path) -> None:
    db_path = tmp_path / "nested" / "configured.db"
    settings = Settings(database_url=f"sqlite:///{db_path.as_posix()}")
    url = resolve_database_url(settings)
    database = Database(url)

    assert url.database == db_path.as_posix()
    assert not db_path.exists()
    database.dispose()


def test_provider_create_retrieve_update_and_toggle(database: Database) -> None:
    repository = ProviderRepository(database)
    created = repository.create_provider(
        ProviderCreate(name="ollama", provider_type="local", base_url="http://localhost:11434")
    )

    assert repository.get_provider("ollama").id == created.id
    assert [provider.name for provider in repository.list_providers()] == ["ollama"]
    assert repository.update_provider("ollama", ProviderUpdate(base_url=None)).base_url is None
    assert repository.disable_provider("ollama").enabled is False
    assert repository.enable_provider("ollama").enabled is True
    assert [provider.name for provider in repository.list_providers(enabled_only=True)] == [
        "ollama"
    ]
    assert created.created_at.tzinfo == UTC
    assert created.updated_at.tzinfo == UTC


def test_provider_duplicate_and_missing_record(database: Database) -> None:
    repository = ProviderRepository(database)
    data = ProviderCreate(name="ollama", provider_type="local")
    repository.create_provider(data)

    with pytest.raises(DuplicateRecordError, match="already registered"):
        repository.create_provider(data)
    with pytest.raises(RecordNotFoundError, match="not found"):
        repository.disable_provider("missing")


def test_provider_schema_rejects_credentials_in_base_url() -> None:
    with pytest.raises(ValueError, match="credentials"):
        ProviderCreate(
            name="hosted",
            provider_type="remote",
            base_url="https://user:password@example.test",
        )

    with pytest.raises(ValueError, match="query parameters"):
        ProviderCreate(
            name="hosted",
            provider_type="remote",
            base_url="https://example.test?api_key=secret",
        )


def test_model_create_relationship_update_duplicate_and_missing_provider(
    database: Database,
) -> None:
    provider_id = _create_provider(ProviderRepository(database))
    repository = ModelRepository(database)
    created = repository.create_model(
        ModelCreate(
            provider_id=provider_id,
            model_identifier="coder:7b",
            display_name="Coder",
            context_length=8192,
            capabilities=["chat", "code"],
        )
    )

    assert object_session(created) is None
    assert created.provider.id == provider_id
    assert created.provider.name == "ollama"
    assert repository.get_model(provider_id, "coder:7b").id == created.id
    listed_models = repository.list_models(provider_id=provider_id)
    assert [model.model_identifier for model in listed_models] == ["coder:7b"]
    assert repository.disable_model(provider_id, "coder:7b").enabled is False
    updated = repository.update_model(
        provider_id,
        "coder:7b",
        ModelUpdate(display_name="Updated Coder", capabilities=None),
    )
    assert updated.display_name == "Updated Coder"
    assert updated.capabilities is None

    with pytest.raises(DuplicateRecordError, match="already registered"):
        repository.create_model(ModelCreate(provider_id=provider_id, model_identifier="coder:7b"))
    with pytest.raises(RecordNotFoundError, match="Provider ID"):
        repository.create_model(ModelCreate(provider_id=999, model_identifier="orphan"))


def test_usage_creation_summary_and_missing_tokens(database: Database) -> None:
    repository = UsageRepository(database)
    repository.create_usage_record(
        UsageRecordCreate(
            provider="ollama",
            model="coder:7b",
            task_type="editing",
            input_tokens=12,
            output_tokens=5,
            latency=0.25,
            success=True,
        )
    )
    missing_usage = repository.create_usage_record(
        UsageRecordCreate(provider="ollama", model="coder:7b", task_type="editing")
    )

    assert missing_usage.input_tokens is None
    assert missing_usage.output_tokens is None
    assert missing_usage.created_at.tzinfo == UTC
    assert len(repository.list_usage_records(provider="ollama", limit=10)) == 2
    summary = repository.get_usage_summary(provider="ollama", task_type="editing")
    assert summary.record_count == 2
    assert summary.success_count == 1
    assert summary.failure_count == 1
    assert summary.input_tokens == 12
    assert summary.output_tokens == 5
    assert summary.average_latency == pytest.approx(0.25)


def test_database_enables_foreign_keys_and_closes_session(database: Database) -> None:
    with database.session_scope() as session:
        assert session.execute(text("PRAGMA foreign_keys")).scalar_one() == 1

    assert database.engine.pool.checkedout() == 0
    table_names = set(inspect(database.engine).get_table_names())
    assert {"providers", "models", "model_usage"} <= table_names


def test_schema_has_only_three_application_tables(database: Database) -> None:
    tables = set(inspect(database.engine).get_table_names())

    assert tables == {"providers", "models", "model_usage"}
