"""add file_id to data_sources

Revision ID: 202608110003
Revises: 202608110002
Create Date: 2026-08-11
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "202608110003"
down_revision = "202608110002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("data_sources", sa.Column("file_id", sa.String(length=128), nullable=True))
    op.create_index("ix_data_sources_file_id", "data_sources", ["file_id"])


def downgrade() -> None:
    op.drop_index("ix_data_sources_file_id", table_name="data_sources")
    op.drop_column("data_sources", "file_id")
