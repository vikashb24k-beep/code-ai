"""Create provider, model, and model usage tables."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "providers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("provider_type", sa.String(length=100), nullable=False),
        sa.Column("base_url", sa.String(length=2048), nullable=True),
        sa.Column("enabled", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "models",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("provider_id", sa.Integer(), nullable=False),
        sa.Column("model_identifier", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=True),
        sa.Column("context_length", sa.Integer(), nullable=True),
        sa.Column("capabilities", sa.JSON(), nullable=True),
        sa.Column("enabled", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["provider_id"], ["providers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "provider_id",
            "model_identifier",
            name="uq_models_provider_identifier",
        ),
    )
    op.create_index("ix_models_provider_id", "models", ["provider_id"], unique=False)
    op.create_table(
        "model_usage",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(length=100), nullable=False),
        sa.Column("model", sa.String(length=255), nullable=True),
        sa.Column("task_type", sa.String(length=100), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("latency", sa.Float(), nullable=True),
        sa.Column("success", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_model_usage_provider_created",
        "model_usage",
        ["provider", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_model_usage_model_created",
        "model_usage",
        ["model", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_model_usage_task_created",
        "model_usage",
        ["task_type", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_model_usage_success_created",
        "model_usage",
        ["success", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_model_usage_success_created", table_name="model_usage")
    op.drop_index("ix_model_usage_task_created", table_name="model_usage")
    op.drop_index("ix_model_usage_model_created", table_name="model_usage")
    op.drop_index("ix_model_usage_provider_created", table_name="model_usage")
    op.drop_table("model_usage")
    op.drop_index("ix_models_provider_id", table_name="models")
    op.drop_table("models")
    op.drop_table("providers")
