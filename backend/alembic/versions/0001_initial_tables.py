"""Create predictions and model_versions tables.

Revision ID: 0001_initial_tables
Revises:
Create Date: 2026-12-22 09:35:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial_tables"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    json_type = postgresql.JSONB(astext_type=sa.Text()).with_variant(sa.JSON(), "sqlite")

    op.create_table(
        "predictions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("student_features", json_type, nullable=False),
        sa.Column("predicted_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("model_version", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_predictions_model_version", "predictions", ["model_version"])
    op.create_index("ix_predictions_created_at", "predictions", ["created_at"])

    op.create_table(
        "model_versions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("model_name", sa.String(length=150), nullable=False),
        sa.Column("model_version", sa.String(length=50), nullable=False),
        sa.Column("algorithm", sa.String(length=100), nullable=False),
        sa.Column("evaluation_metrics", json_type, nullable=False),
        sa.Column("artifact_reference", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_model_versions_model_version",
        "model_versions",
        ["model_version"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_model_versions_model_version", table_name="model_versions")
    op.drop_table("model_versions")
    op.drop_index("ix_predictions_created_at", table_name="predictions")
    op.drop_index("ix_predictions_model_version", table_name="predictions")
    op.drop_table("predictions")
