"""create feature evidence and feature jobs

Revision ID: 202608110004
Revises: 202608110003
Create Date: 2026-08-11
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "202608110004"
down_revision = "202608110003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "feature_evidences",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("feature_name", sa.String(length=160), nullable=False),
        sa.Column("feature_version", sa.String(length=40), nullable=False),
        sa.Column("domain", sa.String(length=40), nullable=False),
        sa.Column("value", sa.Numeric(18, 6), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("confidence", sa.Numeric(5, 4), nullable=False),
        sa.Column("sample_size", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("data_completeness", sa.Numeric(5, 4), nullable=False, server_default="0"),
        sa.Column("historical_coverage", sa.Numeric(5, 4), nullable=False, server_default="0"),
        sa.Column("time_window", sa.String(length=8), nullable=False),
        sa.Column("source_entities", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("required_fields", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("formula", sa.Text(), nullable=False),
        sa.Column("limitations", sa.Text(), nullable=False),
        sa.Column("calculated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("data_quality_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_feature_evidence_workspace_feature_time", "feature_evidences", ["workspace_id", "feature_name", "time_window"])
    op.create_index("ix_feature_evidence_workspace_calculated_at", "feature_evidences", ["workspace_id", "calculated_at"])
    op.create_index("ix_feature_evidences_feature_name", "feature_evidences", ["feature_name"])

    op.create_table(
        "feature_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("requested_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("feature_name", sa.String(length=160), nullable=True),
        sa.Column("feature_version", sa.String(length=40), nullable=True),
        sa.Column("time_window", sa.String(length=8), nullable=False),
        sa.Column("progress", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("features_processed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("request_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requested_by"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_feature_jobs_workspace_status", "feature_jobs", ["workspace_id", "status"])
    op.create_index("ix_feature_jobs_workspace_feature", "feature_jobs", ["workspace_id", "feature_name"])


def downgrade() -> None:
    op.drop_index("ix_feature_jobs_workspace_feature", table_name="feature_jobs")
    op.drop_index("ix_feature_jobs_workspace_status", table_name="feature_jobs")
    op.drop_table("feature_jobs")
    op.drop_index("ix_feature_evidences_feature_name", table_name="feature_evidences")
    op.drop_index("ix_feature_evidence_workspace_calculated_at", table_name="feature_evidences")
    op.drop_index("ix_feature_evidence_workspace_feature_time", table_name="feature_evidences")
    op.drop_table("feature_evidences")
