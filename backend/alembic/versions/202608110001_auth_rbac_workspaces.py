"""Add authentication, RBAC, workspaces, and audit logging.

Revision ID: 202608110001
Revises: 202607210002
Create Date: 2026-08-11
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "202608110001"
down_revision: str | None = "202607210002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

audit_action = postgresql.ENUM(
    "login",
    "login_failed",
    "logout",
    "password_changed",
    "password_reset",
    "user_created",
    "role_changed",
    "membership_created",
    "membership_removed",
    name="audit_action",
    create_type=False,
)


def upgrade() -> None:
    op.execute("ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'owner'")
    audit_action.create(op.get_bind(), checkfirst=True)

    op.add_column("users", sa.Column("password_hash", sa.String(length=255), nullable=True))
    op.execute("UPDATE users SET password_hash = hashed_password WHERE password_hash IS NULL")
    op.alter_column("users", "password_hash", nullable=False)
    op.add_column("users", sa.Column("first_name", sa.String(length=120), nullable=True))
    op.add_column("users", sa.Column("last_name", sa.String(length=120), nullable=True))
    op.execute(
        """
        UPDATE users
        SET
            first_name = COALESCE(NULLIF(split_part(full_name, ' ', 1), ''), 'HELIX'),
            last_name = COALESCE(NULLIF(trim(substr(full_name, length(split_part(full_name, ' ', 1)) + 1)), ''), 'User')
        WHERE first_name IS NULL OR last_name IS NULL
        """
    )
    op.alter_column("users", "first_name", nullable=False)
    op.alter_column("users", "last_name", nullable=False)
    op.add_column("users", sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))
    op.drop_column("users", "hashed_password")
    op.drop_column("users", "full_name")

    op.create_table(
        "workspaces",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("slug", name="uq_workspaces_slug"),
    )
    op.create_index("ix_workspaces_deleted_at", "workspaces", ["deleted_at"])
    op.create_index("ix_workspaces_owner_id", "workspaces", ["owner_id"])
    op.create_index("ix_workspaces_owner_slug", "workspaces", ["owner_id", "slug"])
    op.create_index("ix_workspaces_slug", "workspaces", ["slug"])

    op.create_table(
        "workspace_memberships",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("role", postgresql.ENUM(name="user_role", create_type=False), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("workspace_id", "user_id", name="uq_workspace_memberships_workspace_user"),
    )
    op.create_index("ix_workspace_memberships_user_id", "workspace_memberships", ["user_id"])
    op.create_index(
        "ix_workspace_memberships_user_workspace",
        "workspace_memberships",
        ["user_id", "workspace_id"],
    )
    op.create_index("ix_workspace_memberships_workspace_id", "workspace_memberships", ["workspace_id"])
    op.create_index(
        "ix_workspace_memberships_workspace_role",
        "workspace_memberships",
        ["workspace_id", "role"],
    )

    op.create_table(
        "refresh_token_families",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reuse_detected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_refresh_token_families_revoked_at", "refresh_token_families", ["revoked_at"])
    op.create_index("ix_refresh_token_families_user_id", "refresh_token_families", ["user_id"])
    op.create_index(
        "ix_refresh_token_families_user_workspace",
        "refresh_token_families",
        ["user_id", "workspace_id"],
    )
    op.create_index("ix_refresh_token_families_workspace_id", "refresh_token_families", ["workspace_id"])

    op.create_table(
        "refresh_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("family_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("jti_hash", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rotated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("replaced_by_jti_hash", sa.String(length=128), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
        sa.Column("is_used", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["family_id"], ["refresh_token_families.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("jti_hash", name="uq_refresh_tokens_jti_hash"),
    )
    op.create_index("ix_refresh_tokens_expires_at", "refresh_tokens", ["expires_at"])
    op.create_index("ix_refresh_tokens_family_created_at", "refresh_tokens", ["family_id", "created_at"])
    op.create_index("ix_refresh_tokens_family_id", "refresh_tokens", ["family_id"])
    op.create_index("ix_refresh_tokens_revoked_at", "refresh_tokens", ["revoked_at"])
    op.create_index("ix_refresh_tokens_user_expires_at", "refresh_tokens", ["user_id", "expires_at"])
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])

    op.create_table(
        "password_reset_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("requested_ip", sa.String(length=64), nullable=True),
        sa.Column("requested_user_agent", sa.String(length=512), nullable=True),
        sa.Column("is_used", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("token_hash", name="uq_password_reset_tokens_token_hash"),
    )
    op.create_index("ix_password_reset_tokens_expires_at", "password_reset_tokens", ["expires_at"])
    op.create_index("ix_password_reset_tokens_revoked_at", "password_reset_tokens", ["revoked_at"])
    op.create_index(
        "ix_password_reset_tokens_user_expires_at",
        "password_reset_tokens",
        ["user_id", "expires_at"],
    )
    op.create_index("ix_password_reset_tokens_user_id", "password_reset_tokens", ["user_id"])

    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action", audit_action, nullable=False),
        sa.Column("resource_type", sa.String(length=120), nullable=True),
        sa.Column("resource_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_user_action_created_at", "audit_logs", ["user_id", "action", "created_at"])
    op.create_index("ix_audit_logs_user_id", "audit_logs", ["user_id"])
    op.create_index(
        "ix_audit_logs_workspace_action_created_at",
        "audit_logs",
        ["workspace_id", "action", "created_at"],
    )
    op.create_index("ix_audit_logs_workspace_id", "audit_logs", ["workspace_id"])

    scoped_tables = (
        "merchants",
        "customers",
        "products",
        "orders",
        "transactions",
        "refunds",
        "reviews",
        "merchant_features",
        "merchant_genomes",
        "merchant_embeddings",
        "simulation_runs",
        "ai_reports",
    )
    for table_name in scoped_tables:
        op.add_column(table_name, sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=True))
        op.create_foreign_key(
            f"fk_{table_name}_workspace_id_workspaces",
            table_name,
            "workspaces",
            ["workspace_id"],
            ["id"],
            ondelete="CASCADE",
        )
        op.create_index(f"ix_{table_name}_workspace_id", table_name, ["workspace_id"])

    op.create_index("ix_merchants_workspace_industry", "merchants", ["workspace_id", "industry"])
    op.create_index("ix_customers_workspace_merchant", "customers", ["workspace_id", "merchant_id"])
    op.create_index("ix_products_workspace_merchant", "products", ["workspace_id", "merchant_id"])
    op.create_index("ix_orders_workspace_order_date", "orders", ["workspace_id", "order_date"])
    op.create_index(
        "ix_transactions_workspace_transaction_date",
        "transactions",
        ["workspace_id", "transaction_date"],
    )
    op.create_index("ix_refunds_workspace_refund_date", "refunds", ["workspace_id", "refund_date"])
    op.create_index("ix_reviews_workspace_review_date", "reviews", ["workspace_id", "review_date"])
    op.create_index(
        "ix_merchant_features_workspace_generated_at",
        "merchant_features",
        ["workspace_id", "generated_at"],
    )
    op.create_index(
        "ix_merchant_genomes_workspace_generated_at",
        "merchant_genomes",
        ["workspace_id", "generated_at"],
    )
    op.create_index(
        "ix_merchant_embeddings_workspace_generated_at",
        "merchant_embeddings",
        ["workspace_id", "generated_at"],
    )
    op.create_index(
        "ix_simulation_runs_workspace_created_at",
        "simulation_runs",
        ["workspace_id", "created_at"],
    )
    op.create_index("ix_ai_reports_workspace_created_at", "ai_reports", ["workspace_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_ai_reports_workspace_created_at", table_name="ai_reports")
    op.drop_index("ix_simulation_runs_workspace_created_at", table_name="simulation_runs")
    op.drop_index("ix_merchant_embeddings_workspace_generated_at", table_name="merchant_embeddings")
    op.drop_index("ix_merchant_genomes_workspace_generated_at", table_name="merchant_genomes")
    op.drop_index("ix_merchant_features_workspace_generated_at", table_name="merchant_features")
    op.drop_index("ix_reviews_workspace_review_date", table_name="reviews")
    op.drop_index("ix_refunds_workspace_refund_date", table_name="refunds")
    op.drop_index("ix_transactions_workspace_transaction_date", table_name="transactions")
    op.drop_index("ix_orders_workspace_order_date", table_name="orders")
    op.drop_index("ix_products_workspace_merchant", table_name="products")
    op.drop_index("ix_customers_workspace_merchant", table_name="customers")
    op.drop_index("ix_merchants_workspace_industry", table_name="merchants")

    for table_name in (
        "ai_reports",
        "simulation_runs",
        "merchant_embeddings",
        "merchant_genomes",
        "merchant_features",
        "reviews",
        "refunds",
        "transactions",
        "orders",
        "products",
        "customers",
        "merchants",
    ):
        op.drop_index(f"ix_{table_name}_workspace_id", table_name=table_name)
        op.drop_constraint(f"fk_{table_name}_workspace_id_workspaces", table_name, type_="foreignkey")
        op.drop_column(table_name, "workspace_id")

    op.drop_index("ix_audit_logs_workspace_id", table_name="audit_logs")
    op.drop_index("ix_audit_logs_workspace_action_created_at", table_name="audit_logs")
    op.drop_index("ix_audit_logs_user_id", table_name="audit_logs")
    op.drop_index("ix_audit_logs_user_action_created_at", table_name="audit_logs")
    op.drop_index("ix_audit_logs_action", table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_index("ix_password_reset_tokens_user_id", table_name="password_reset_tokens")
    op.drop_index("ix_password_reset_tokens_user_expires_at", table_name="password_reset_tokens")
    op.drop_index("ix_password_reset_tokens_revoked_at", table_name="password_reset_tokens")
    op.drop_index("ix_password_reset_tokens_expires_at", table_name="password_reset_tokens")
    op.drop_table("password_reset_tokens")

    op.drop_index("ix_refresh_tokens_user_id", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_user_expires_at", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_revoked_at", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_family_id", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_family_created_at", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_expires_at", table_name="refresh_tokens")
    op.drop_table("refresh_tokens")

    op.drop_index("ix_refresh_token_families_workspace_id", table_name="refresh_token_families")
    op.drop_index("ix_refresh_token_families_user_workspace", table_name="refresh_token_families")
    op.drop_index("ix_refresh_token_families_user_id", table_name="refresh_token_families")
    op.drop_index("ix_refresh_token_families_revoked_at", table_name="refresh_token_families")
    op.drop_table("refresh_token_families")

    op.drop_index("ix_workspace_memberships_workspace_role", table_name="workspace_memberships")
    op.drop_index("ix_workspace_memberships_workspace_id", table_name="workspace_memberships")
    op.drop_index("ix_workspace_memberships_user_workspace", table_name="workspace_memberships")
    op.drop_index("ix_workspace_memberships_user_id", table_name="workspace_memberships")
    op.drop_table("workspace_memberships")

    op.drop_index("ix_workspaces_slug", table_name="workspaces")
    op.drop_index("ix_workspaces_owner_slug", table_name="workspaces")
    op.drop_index("ix_workspaces_owner_id", table_name="workspaces")
    op.drop_index("ix_workspaces_deleted_at", table_name="workspaces")
    op.drop_table("workspaces")

    op.add_column("users", sa.Column("full_name", sa.String(length=160), nullable=True))
    op.execute("UPDATE users SET full_name = trim(first_name || ' ' || last_name)")
    op.alter_column("users", "full_name", nullable=False)
    op.add_column("users", sa.Column("hashed_password", sa.String(length=255), nullable=True))
    op.execute("UPDATE users SET hashed_password = password_hash")
    op.alter_column("users", "hashed_password", nullable=False)
    op.drop_column("users", "last_login_at")
    op.drop_column("users", "last_name")
    op.drop_column("users", "first_name")
    op.drop_column("users", "password_hash")

    audit_action.drop(op.get_bind(), checkfirst=True)
