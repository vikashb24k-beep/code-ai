"""Database URL resolution and SQLAlchemy engine lifecycle."""

from __future__ import annotations

import os
import sqlite3
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import URL, Engine, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import Session, sessionmaker

from backend.app.config import Settings


def default_database_path() -> Path:
    """Return the platform's user data path for the SQLite database."""
    if sys.platform == "win32":
        data_dir = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        data_dir = Path.home() / "Library" / "Application Support"
    else:
        data_dir = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return data_dir / "code-ai" / "code-ai.db"


def resolve_database_url(settings: Settings | None = None) -> URL:
    """Resolve the configured URL or a SQLite URL in the user data directory."""
    configured_url = settings.database_url if settings is not None else None
    if configured_url:
        try:
            return make_url(configured_url)
        except (ArgumentError, TypeError, ValueError) as exc:
            raise ValueError("The configured database URL is invalid.") from exc
    return URL.create("sqlite", database=str(default_database_path()))


def ensure_sqlite_parent(url: URL) -> None:
    """Create the parent directory for a file-backed SQLite database."""
    if url.get_backend_name() != "sqlite":
        return
    database = url.database
    if database is None or database == ":memory:" or database.startswith("file:"):
        return
    Path(database).expanduser().parent.mkdir(parents=True, exist_ok=True)


class Database:
    """Own a SQLAlchemy engine and provide transaction-scoped sessions."""

    def __init__(self, url: str | URL) -> None:
        try:
            self.url = make_url(url) if isinstance(url, str) else url
            connect_args = (
                {"check_same_thread": False} if self.url.get_backend_name() == "sqlite" else {}
            )
            self.engine: Engine = create_engine(
                self.url,
                connect_args=connect_args,
                pool_pre_ping=True,
            )
        except (TypeError, ValueError) as exc:
            raise ValueError("Database configuration is invalid.") from exc

        if self.url.get_backend_name() == "sqlite":
            event.listen(self.engine, "connect", self._enable_sqlite_foreign_keys)

        self._session_factory = sessionmaker(
            bind=self.engine,
            autoflush=False,
            expire_on_commit=False,
        )

    @classmethod
    def from_settings(cls, settings: Settings) -> Database:
        """Create a database lifecycle from application settings."""
        return cls(resolve_database_url(settings))

    @staticmethod
    def _enable_sqlite_foreign_keys(
        connection: sqlite3.Connection,
        _record: object,
    ) -> None:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    @contextmanager
    def session_scope(self) -> Iterator[Session]:
        """Yield a session that commits on success and rolls back on failure."""
        ensure_sqlite_parent(self.url)
        session = self._session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def dispose(self) -> None:
        """Release pooled database connections."""
        self.engine.dispose()
