"""Database repository exceptions."""


class DatabaseRepositoryError(Exception):
    """Base exception for repository operations."""


class RecordNotFoundError(DatabaseRepositoryError):
    """A requested database record does not exist."""


class DuplicateRecordError(DatabaseRepositoryError):
    """A uniqueness constraint rejected a duplicate record."""
