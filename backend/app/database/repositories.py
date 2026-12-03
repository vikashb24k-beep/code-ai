"""Focused repositories for provider, model, and generation usage records."""

from __future__ import annotations

from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from backend.app.database.config import Database
from backend.app.database.exceptions import DuplicateRecordError, RecordNotFoundError
from backend.app.database.models import Model, ModelUsage, Provider
from backend.app.database.schemas import (
    ModelCreate,
    ModelUpdate,
    ProviderCreate,
    ProviderUpdate,
    UsageRecordCreate,
    UsageSummary,
)


class ProviderRepository:
    """Provider configuration persistence operations."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def create_provider(self, data: ProviderCreate) -> Provider:
        with self._database.session_scope() as session:
            provider = Provider(**data.model_dump())
            session.add(provider)
            try:
                session.flush()
            except IntegrityError as exc:
                raise DuplicateRecordError(
                    f"Provider '{data.name}' is already registered."
                ) from exc
            return provider

    def get_provider(self, name: str) -> Provider | None:
        with self._database.session_scope() as session:
            return session.scalar(select(Provider).where(Provider.name == name))

    def list_providers(self, *, enabled_only: bool = False) -> list[Provider]:
        statement = select(Provider).order_by(Provider.name)
        if enabled_only:
            statement = statement.where(Provider.enabled.is_(True))
        with self._database.session_scope() as session:
            return list(session.scalars(statement))

    def update_provider(self, name: str, data: ProviderUpdate) -> Provider:
        with self._database.session_scope() as session:
            provider = session.scalar(select(Provider).where(Provider.name == name))
            if provider is None:
                raise RecordNotFoundError(f"Provider '{name}' was not found.")
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(provider, field, value)
            session.flush()
            return provider

    def enable_provider(self, name: str) -> Provider:
        return self._set_enabled(name, True)

    def disable_provider(self, name: str) -> Provider:
        return self._set_enabled(name, False)

    def _set_enabled(self, name: str, enabled: bool) -> Provider:
        return self.update_provider(name, ProviderUpdate(enabled=enabled))


class ModelRepository:
    """Provider model metadata persistence operations."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def create_model(self, data: ModelCreate) -> Model:
        with self._database.session_scope() as session:
            if session.get(Provider, data.provider_id) is None:
                raise RecordNotFoundError(f"Provider ID {data.provider_id} was not found.")
            model = Model(**data.model_dump())
            session.add(model)
            try:
                session.flush()
            except IntegrityError as exc:
                raise DuplicateRecordError(
                    f"Model '{data.model_identifier}' is already registered for this provider."
                ) from exc
            statement = (
                select(Model).options(joinedload(Model.provider)).where(Model.id == model.id)
            )
            return session.execute(statement).unique().scalar_one()

    def get_model(self, provider_id: int, model_identifier: str) -> Model | None:
        statement = select(Model).where(
            Model.provider_id == provider_id,
            Model.model_identifier == model_identifier,
        )
        with self._database.session_scope() as session:
            return session.scalar(statement)

    def list_models(
        self,
        *,
        provider_id: int | None = None,
        enabled_only: bool = False,
    ) -> list[Model]:
        statement = select(Model).order_by(Model.model_identifier)
        if provider_id is not None:
            statement = statement.where(Model.provider_id == provider_id)
        if enabled_only:
            statement = statement.where(Model.enabled.is_(True))
        with self._database.session_scope() as session:
            return list(session.scalars(statement))

    def update_model(
        self,
        provider_id: int,
        model_identifier: str,
        data: ModelUpdate,
    ) -> Model:
        with self._database.session_scope() as session:
            model = session.scalar(
                select(Model).where(
                    Model.provider_id == provider_id,
                    Model.model_identifier == model_identifier,
                )
            )
            if model is None:
                raise RecordNotFoundError(f"Model '{model_identifier}' was not found.")
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(model, field, value)
            session.flush()
            return model

    def enable_model(self, provider_id: int, model_identifier: str) -> Model:
        return self._set_enabled(provider_id, model_identifier, True)

    def disable_model(self, provider_id: int, model_identifier: str) -> Model:
        return self._set_enabled(provider_id, model_identifier, False)

    def _set_enabled(self, provider_id: int, model_identifier: str, enabled: bool) -> Model:
        return self.update_model(
            provider_id,
            model_identifier,
            ModelUpdate(enabled=enabled),
        )


class UsageRepository:
    """Generation usage persistence and aggregation."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def create_usage_record(self, data: UsageRecordCreate) -> ModelUsage:
        with self._database.session_scope() as session:
            record = ModelUsage(**data.model_dump())
            session.add(record)
            session.flush()
            return record

    def update_usage_record(
        self,
        record_id: int,
        *,
        model: str | None,
        input_tokens: int | None,
        output_tokens: int | None,
        latency: float,
        success: bool,
        error: str | None,
    ) -> ModelUsage:
        with self._database.session_scope() as session:
            record = session.get(ModelUsage, record_id)
            if record is None:
                raise RecordNotFoundError(f"Usage record ID {record_id} was not found.")
            record.model = model
            record.input_tokens = input_tokens
            record.output_tokens = output_tokens
            record.latency = latency
            record.success = success
            record.error = error
            session.flush()
            return record

    def list_usage_records(
        self,
        *,
        provider: str | None = None,
        model: str | None = None,
        task_type: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ModelUsage]:
        if not 1 <= limit <= 1000 or offset < 0:
            raise ValueError("Usage pagination requires limit 1-1000 and a non-negative offset.")
        statement = select(ModelUsage).order_by(ModelUsage.created_at.desc(), ModelUsage.id.desc())
        if provider is not None:
            statement = statement.where(ModelUsage.provider == provider)
        if model is not None:
            statement = statement.where(ModelUsage.model == model)
        if task_type is not None:
            statement = statement.where(ModelUsage.task_type == task_type)
        statement = statement.limit(limit).offset(offset)
        with self._database.session_scope() as session:
            return list(session.scalars(statement))

    def get_usage_summary(
        self,
        *,
        provider: str | None = None,
        model: str | None = None,
        task_type: str | None = None,
    ) -> UsageSummary:
        statement = select(
            func.count(ModelUsage.id),
            func.coalesce(func.sum(case((ModelUsage.success.is_(True), 1), else_=0)), 0),
            func.coalesce(func.sum(case((ModelUsage.success.is_(False), 1), else_=0)), 0),
            func.coalesce(func.sum(ModelUsage.input_tokens), 0),
            func.coalesce(func.sum(ModelUsage.output_tokens), 0),
            func.avg(ModelUsage.latency),
        )
        if provider is not None:
            statement = statement.where(ModelUsage.provider == provider)
        if model is not None:
            statement = statement.where(ModelUsage.model == model)
        if task_type is not None:
            statement = statement.where(ModelUsage.task_type == task_type)
        with self._database.session_scope() as session:
            row = session.execute(statement).one()
        return UsageSummary(
            record_count=row[0],
            success_count=row[1],
            failure_count=row[2],
            input_tokens=row[3],
            output_tokens=row[4],
            average_latency=row[5],
        )
