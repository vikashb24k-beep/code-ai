from alembic import context
from sqlalchemy import engine_from_config, pool
from sqlalchemy.engine import make_url

from backend.app.config import get_settings
from backend.app.database.config import ensure_sqlite_parent, resolve_database_url
from backend.app.database.models import Base

config = context.config
configured_url = config.get_main_option("sqlalchemy.url")
database_url = (
    make_url(configured_url)
    if configured_url and configured_url != "sqlite:///unused.db"
    else resolve_database_url(get_settings())
)
ensure_sqlite_parent(database_url)
config.set_main_option(
    "sqlalchemy.url",
    database_url.render_as_string(hide_password=False).replace("%", "%%"),
)
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=database_url.render_as_string(hide_password=False),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connect_args = (
        {"check_same_thread": False} if database_url.get_backend_name() == "sqlite" else {}
    )
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        connect_args=connect_args,
    )
    with connectable.connect() as connection:
        if database_url.get_backend_name() == "sqlite":
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            # Keep Alembic from mistaking the PRAGMA's autobegin for an external transaction.
            connection.commit()
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()
    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
