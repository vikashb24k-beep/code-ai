from __future__ import annotations

from alembic import command
from alembic.config import Config
from sqlalchemy import URL, create_engine, inspect, text


def test_migration_creates_three_tables_indexes_and_foreign_key(tmp_path) -> None:
    database_path = tmp_path / "migration-test.db"
    database_url = URL.create("sqlite", database=str(database_path))
    config = Config("alembic.ini")
    config.set_main_option(
        "sqlalchemy.url",
        database_url.render_as_string(hide_password=False).replace("%", "%%"),
    )

    command.upgrade(config, "head")

    version_engine = create_engine(database_url)
    try:
        with version_engine.connect() as connection:
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    finally:
        version_engine.dispose()

    command.upgrade(config, "head")

    engine = create_engine(database_url)
    try:
        inspector = inspect(engine)
        assert set(inspector.get_table_names()) == {
            "alembic_version",
            "model_usage",
            "models",
            "providers",
        }
        assert {
            "ix_model_usage_model_created",
            "ix_model_usage_provider_created",
            "ix_model_usage_success_created",
            "ix_model_usage_task_created",
        } <= {index["name"] for index in inspector.get_indexes("model_usage")}
        assert inspector.get_foreign_keys("models")[0]["referred_table"] == "providers"
    finally:
        engine.dispose()
