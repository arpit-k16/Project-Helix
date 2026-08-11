"""Create canonical business model tables.

Revision ID: 202607210002
Revises: 202607210001
Create Date: 2026-07-21
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
from pgvector.sqlalchemy import Vector
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "202607210002"
down_revision: str | None = "202607210001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

business_size = postgresql.ENUM(
    "micro",
    "small",
    "mid_market",
    "enterprise",
    name="business_size",
    create_type=False,
)
order_status = postgresql.ENUM(
    "pending",
    "paid",
    "processing",
    "shipped",
    "delivered",
    "cancelled",
    "refunded",
    name="order_status",
    create_type=False,
)
payment_method = postgresql.ENUM(
    "credit_card",
    "debit_card",
    "bank_transfer",
    "digital_wallet",
    "cash",
    "other",
    name="payment_method",
    create_type=False,
)
payment_status = postgresql.ENUM(
    "pending",
    "authorized",
    "paid",
    "failed",
    "refunded",
    "partially_refunded",
    name="payment_status",
    create_type=False,
)
review_sentiment = postgresql.ENUM(
    "positive",
    "neutral",
    "negative",
    "mixed",
    name="review_sentiment",
    create_type=False,
)
report_type = postgresql.ENUM(
    "executive_summary",
    "risk_assessment",
    "growth_diagnostic",
    "operations_review",
    "cash_flow_review",
    name="report_type",
    create_type=False,
)


def audit_columns() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    ]


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    bind = op.get_bind()
    for enum_type in (
        business_size,
        order_status,
        payment_method,
        payment_status,
        review_sentiment,
        report_type,
    ):
        enum_type.create(bind, checkfirst=True)

    op.create_table(
        "merchants",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_name", sa.String(length=200), nullable=False),
        sa.Column("industry", sa.String(length=120), nullable=False),
        sa.Column("country", sa.String(length=2), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("business_size", business_size, nullable=False),
        *audit_columns(),
    )
    op.create_index("ix_merchants_business_size", "merchants", ["business_size"])
    op.create_index("ix_merchants_country", "merchants", ["country"])
    op.create_index("ix_merchants_deleted_at", "merchants", ["deleted_at"])
    op.create_index("ix_merchants_industry", "merchants", ["industry"])

    op.create_table(
        "customers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("merchant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("customer_code", sa.String(length=120), nullable=False),
        sa.Column("first_name", sa.String(length=120), nullable=True),
        sa.Column("last_name", sa.String(length=120), nullable=True),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("city", sa.String(length=120), nullable=True),
        sa.Column("state", sa.String(length=120), nullable=True),
        sa.Column("country", sa.String(length=2), nullable=True),
        sa.Column("signup_date", sa.DateTime(timezone=True), nullable=True),
        *audit_columns(),
        sa.ForeignKeyConstraint(["merchant_id"], ["merchants.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("merchant_id", "customer_code", name="uq_customers_merchant_customer_code"),
    )
    op.create_index("ix_customers_deleted_at", "customers", ["deleted_at"])
    op.create_index("ix_customers_merchant_country", "customers", ["merchant_id", "country"])
    op.create_index("ix_customers_merchant_email", "customers", ["merchant_id", "email"])
    op.create_index("ix_customers_merchant_id", "customers", ["merchant_id"])

    op.create_table(
        "products",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("merchant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sku", sa.String(length=120), nullable=False),
        sa.Column("product_name", sa.String(length=240), nullable=False),
        sa.Column("category", sa.String(length=160), nullable=True),
        sa.Column("price", sa.Numeric(14, 2), nullable=False),
        sa.Column("cost", sa.Numeric(14, 2), nullable=True),
        sa.Column("inventory_quantity", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        *audit_columns(),
        sa.CheckConstraint("price >= 0", name="ck_products_price_non_negative"),
        sa.CheckConstraint("cost IS NULL OR cost >= 0", name="ck_products_cost_non_negative"),
        sa.CheckConstraint(
            "inventory_quantity >= 0",
            name="ck_products_inventory_quantity_non_negative",
        ),
        sa.ForeignKeyConstraint(["merchant_id"], ["merchants.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("merchant_id", "sku", name="uq_products_merchant_sku"),
    )
    op.create_index("ix_products_deleted_at", "products", ["deleted_at"])
    op.create_index("ix_products_merchant_active", "products", ["merchant_id", "active"])
    op.create_index("ix_products_merchant_category", "products", ["merchant_id", "category"])
    op.create_index("ix_products_merchant_id", "products", ["merchant_id"])

    op.create_table(
        "orders",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("merchant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("customer_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", order_status, nullable=False),
        sa.Column("total_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("shipping_days", sa.Integer(), nullable=True),
        sa.Column("delivery_date", sa.DateTime(timezone=True), nullable=True),
        *audit_columns(),
        sa.CheckConstraint("total_amount >= 0", name="ck_orders_total_amount_non_negative"),
        sa.CheckConstraint(
            "shipping_days IS NULL OR shipping_days >= 0",
            name="ck_orders_shipping_days_non_negative",
        ),
        sa.ForeignKeyConstraint(["merchant_id"], ["merchants.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_orders_customer_id", "orders", ["customer_id"])
    op.create_index("ix_orders_customer_order_date", "orders", ["customer_id", "order_date"])
    op.create_index("ix_orders_deleted_at", "orders", ["deleted_at"])
    op.create_index("ix_orders_merchant_id", "orders", ["merchant_id"])
    op.create_index("ix_orders_merchant_order_date", "orders", ["merchant_id", "order_date"])
    op.create_index("ix_orders_merchant_status", "orders", ["merchant_id", "status"])
    op.create_index("ix_orders_order_date", "orders", ["order_date"])

    op.create_table(
        "transactions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("merchant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("payment_method", payment_method, nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("payment_status", payment_status, nullable=False),
        sa.Column("transaction_date", sa.DateTime(timezone=True), nullable=False),
        *audit_columns(),
        sa.CheckConstraint("amount >= 0", name="ck_transactions_amount_non_negative"),
        sa.ForeignKeyConstraint(["merchant_id"], ["merchants.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_transactions_deleted_at", "transactions", ["deleted_at"])
    op.create_index("ix_transactions_merchant_id", "transactions", ["merchant_id"])
    op.create_index(
        "ix_transactions_merchant_transaction_date",
        "transactions",
        ["merchant_id", "transaction_date"],
    )
    op.create_index("ix_transactions_order_id", "transactions", ["order_id"])
    op.create_index(
        "ix_transactions_order_payment_status",
        "transactions",
        ["order_id", "payment_status"],
    )
    op.create_index("ix_transactions_transaction_date", "transactions", ["transaction_date"])

    op.create_table(
        "refunds",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("transaction_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("refund_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("refund_reason", sa.String(length=500), nullable=True),
        sa.Column("refund_date", sa.DateTime(timezone=True), nullable=False),
        *audit_columns(),
        sa.CheckConstraint("refund_amount > 0", name="ck_refunds_refund_amount_positive"),
        sa.ForeignKeyConstraint(["transaction_id"], ["transactions.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_refunds_deleted_at", "refunds", ["deleted_at"])
    op.create_index("ix_refunds_refund_date", "refunds", ["refund_date"])
    op.create_index("ix_refunds_transaction_id", "refunds", ["transaction_id"])
    op.create_index("ix_refunds_transaction_refund_date", "refunds", ["transaction_id", "refund_date"])

    op.create_table(
        "reviews",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("customer_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("sentiment", review_sentiment, nullable=True),
        sa.Column("review_text", sa.Text(), nullable=True),
        sa.Column("review_date", sa.DateTime(timezone=True), nullable=False),
        *audit_columns(),
        sa.CheckConstraint("rating BETWEEN 1 AND 5", name="ck_reviews_rating_between_1_and_5"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("order_id", "customer_id", name="uq_reviews_order_customer"),
    )
    op.create_index("ix_reviews_customer_id", "reviews", ["customer_id"])
    op.create_index("ix_reviews_customer_review_date", "reviews", ["customer_id", "review_date"])
    op.create_index("ix_reviews_deleted_at", "reviews", ["deleted_at"])
    op.create_index("ix_reviews_order_id", "reviews", ["order_id"])
    op.create_index("ix_reviews_order_review_date", "reviews", ["order_id", "review_date"])
    op.create_index("ix_reviews_review_date", "reviews", ["review_date"])

    op.create_table(
        "merchant_features",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("merchant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("feature_name", sa.String(length=160), nullable=False),
        sa.Column("feature_value", sa.Numeric(18, 6), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        *audit_columns(),
        sa.ForeignKeyConstraint(["merchant_id"], ["merchants.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "merchant_id",
            "feature_name",
            "generated_at",
            name="uq_merchant_features_merchant_feature_generated_at",
        ),
    )
    op.create_index("ix_merchant_features_deleted_at", "merchant_features", ["deleted_at"])
    op.create_index(
        "ix_merchant_features_feature_generated_at",
        "merchant_features",
        ["feature_name", "generated_at"],
    )
    op.create_index("ix_merchant_features_generated_at", "merchant_features", ["generated_at"])
    op.create_index(
        "ix_merchant_features_merchant_generated_at",
        "merchant_features",
        ["merchant_id", "generated_at"],
    )
    op.create_index("ix_merchant_features_merchant_id", "merchant_features", ["merchant_id"])

    op.create_table(
        "merchant_genomes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("merchant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("growth", sa.Numeric(8, 5), nullable=False),
        sa.Column("cash_flow", sa.Numeric(8, 5), nullable=False),
        sa.Column("customer", sa.Numeric(8, 5), nullable=False),
        sa.Column("operations", sa.Numeric(8, 5), nullable=False),
        sa.Column("risk", sa.Numeric(8, 5), nullable=False),
        sa.Column("adaptability", sa.Numeric(8, 5), nullable=False),
        sa.Column("fitness", sa.Numeric(8, 5), nullable=False),
        sa.Column("confidence", sa.Numeric(6, 5), nullable=False),
        sa.Column("genome_version", sa.String(length=40), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        *audit_columns(),
        sa.CheckConstraint("growth BETWEEN 0 AND 1", name="ck_merchant_genomes_growth_score"),
        sa.CheckConstraint("cash_flow BETWEEN 0 AND 1", name="ck_merchant_genomes_cash_flow_score"),
        sa.CheckConstraint("customer BETWEEN 0 AND 1", name="ck_merchant_genomes_customer_score"),
        sa.CheckConstraint("operations BETWEEN 0 AND 1", name="ck_merchant_genomes_operations_score"),
        sa.CheckConstraint("risk BETWEEN 0 AND 1", name="ck_merchant_genomes_risk_score"),
        sa.CheckConstraint(
            "adaptability BETWEEN 0 AND 1",
            name="ck_merchant_genomes_adaptability_score",
        ),
        sa.CheckConstraint("fitness BETWEEN 0 AND 1", name="ck_merchant_genomes_fitness_score"),
        sa.CheckConstraint("confidence BETWEEN 0 AND 1", name="ck_merchant_genomes_confidence_score"),
        sa.ForeignKeyConstraint(["merchant_id"], ["merchants.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "merchant_id",
            "genome_version",
            "generated_at",
            name="uq_merchant_genomes_merchant_version_generated_at",
        ),
    )
    op.create_index("ix_merchant_genomes_deleted_at", "merchant_genomes", ["deleted_at"])
    op.create_index("ix_merchant_genomes_generated_at", "merchant_genomes", ["generated_at"])
    op.create_index(
        "ix_merchant_genomes_merchant_generated_at",
        "merchant_genomes",
        ["merchant_id", "generated_at"],
    )
    op.create_index("ix_merchant_genomes_merchant_id", "merchant_genomes", ["merchant_id"])
    op.create_index(
        "ix_merchant_genomes_version_generated_at",
        "merchant_genomes",
        ["genome_version", "generated_at"],
    )

    op.create_table(
        "merchant_embeddings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("merchant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("embedding", Vector(dim=512), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        *audit_columns(),
        sa.ForeignKeyConstraint(["merchant_id"], ["merchants.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_merchant_embeddings_deleted_at", "merchant_embeddings", ["deleted_at"])
    op.create_index("ix_merchant_embeddings_generated_at", "merchant_embeddings", ["generated_at"])
    op.create_index(
        "ix_merchant_embeddings_merchant_generated_at",
        "merchant_embeddings",
        ["merchant_id", "generated_at"],
    )
    op.create_index("ix_merchant_embeddings_merchant_id", "merchant_embeddings", ["merchant_id"])
    op.create_index(
        "ix_merchant_embeddings_embedding_hnsw",
        "merchant_embeddings",
        ["embedding"],
        postgresql_using="hnsw",
        postgresql_with={"m": 16, "ef_construction": 64},
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )

    op.create_table(
        "simulation_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("merchant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("scenario", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("genome_before", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("genome_after", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("confidence", sa.Numeric(6, 5), nullable=False),
        *audit_columns(),
        sa.CheckConstraint("confidence BETWEEN 0 AND 1", name="ck_simulation_runs_confidence_score"),
        sa.ForeignKeyConstraint(["merchant_id"], ["merchants.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_simulation_runs_deleted_at", "simulation_runs", ["deleted_at"])
    op.create_index(
        "ix_simulation_runs_merchant_created_at",
        "simulation_runs",
        ["merchant_id", "created_at"],
    )
    op.create_index("ix_simulation_runs_merchant_id", "simulation_runs", ["merchant_id"])

    op.create_table(
        "ai_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("merchant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("report_type", report_type, nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("recommendations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        *audit_columns(),
        sa.ForeignKeyConstraint(["merchant_id"], ["merchants.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_ai_reports_deleted_at", "ai_reports", ["deleted_at"])
    op.create_index("ix_ai_reports_merchant_created_at", "ai_reports", ["merchant_id", "created_at"])
    op.create_index("ix_ai_reports_merchant_id", "ai_reports", ["merchant_id"])
    op.create_index("ix_ai_reports_merchant_report_type", "ai_reports", ["merchant_id", "report_type"])


def downgrade() -> None:
    op.drop_index("ix_ai_reports_merchant_report_type", table_name="ai_reports")
    op.drop_index("ix_ai_reports_merchant_id", table_name="ai_reports")
    op.drop_index("ix_ai_reports_merchant_created_at", table_name="ai_reports")
    op.drop_index("ix_ai_reports_deleted_at", table_name="ai_reports")
    op.drop_table("ai_reports")

    op.drop_index("ix_simulation_runs_merchant_id", table_name="simulation_runs")
    op.drop_index("ix_simulation_runs_merchant_created_at", table_name="simulation_runs")
    op.drop_index("ix_simulation_runs_deleted_at", table_name="simulation_runs")
    op.drop_table("simulation_runs")

    op.drop_index("ix_merchant_embeddings_embedding_hnsw", table_name="merchant_embeddings")
    op.drop_index("ix_merchant_embeddings_merchant_id", table_name="merchant_embeddings")
    op.drop_index("ix_merchant_embeddings_merchant_generated_at", table_name="merchant_embeddings")
    op.drop_index("ix_merchant_embeddings_generated_at", table_name="merchant_embeddings")
    op.drop_index("ix_merchant_embeddings_deleted_at", table_name="merchant_embeddings")
    op.drop_table("merchant_embeddings")

    op.drop_index("ix_merchant_genomes_version_generated_at", table_name="merchant_genomes")
    op.drop_index("ix_merchant_genomes_merchant_id", table_name="merchant_genomes")
    op.drop_index("ix_merchant_genomes_merchant_generated_at", table_name="merchant_genomes")
    op.drop_index("ix_merchant_genomes_generated_at", table_name="merchant_genomes")
    op.drop_index("ix_merchant_genomes_deleted_at", table_name="merchant_genomes")
    op.drop_table("merchant_genomes")

    op.drop_index("ix_merchant_features_merchant_id", table_name="merchant_features")
    op.drop_index("ix_merchant_features_merchant_generated_at", table_name="merchant_features")
    op.drop_index("ix_merchant_features_generated_at", table_name="merchant_features")
    op.drop_index("ix_merchant_features_feature_generated_at", table_name="merchant_features")
    op.drop_index("ix_merchant_features_deleted_at", table_name="merchant_features")
    op.drop_table("merchant_features")

    op.drop_index("ix_reviews_review_date", table_name="reviews")
    op.drop_index("ix_reviews_order_review_date", table_name="reviews")
    op.drop_index("ix_reviews_order_id", table_name="reviews")
    op.drop_index("ix_reviews_deleted_at", table_name="reviews")
    op.drop_index("ix_reviews_customer_review_date", table_name="reviews")
    op.drop_index("ix_reviews_customer_id", table_name="reviews")
    op.drop_table("reviews")

    op.drop_index("ix_refunds_transaction_refund_date", table_name="refunds")
    op.drop_index("ix_refunds_transaction_id", table_name="refunds")
    op.drop_index("ix_refunds_refund_date", table_name="refunds")
    op.drop_index("ix_refunds_deleted_at", table_name="refunds")
    op.drop_table("refunds")

    op.drop_index("ix_transactions_transaction_date", table_name="transactions")
    op.drop_index("ix_transactions_order_payment_status", table_name="transactions")
    op.drop_index("ix_transactions_order_id", table_name="transactions")
    op.drop_index("ix_transactions_merchant_transaction_date", table_name="transactions")
    op.drop_index("ix_transactions_merchant_id", table_name="transactions")
    op.drop_index("ix_transactions_deleted_at", table_name="transactions")
    op.drop_table("transactions")

    op.drop_index("ix_orders_order_date", table_name="orders")
    op.drop_index("ix_orders_merchant_status", table_name="orders")
    op.drop_index("ix_orders_merchant_order_date", table_name="orders")
    op.drop_index("ix_orders_merchant_id", table_name="orders")
    op.drop_index("ix_orders_deleted_at", table_name="orders")
    op.drop_index("ix_orders_customer_order_date", table_name="orders")
    op.drop_index("ix_orders_customer_id", table_name="orders")
    op.drop_table("orders")

    op.drop_index("ix_products_merchant_id", table_name="products")
    op.drop_index("ix_products_merchant_category", table_name="products")
    op.drop_index("ix_products_merchant_active", table_name="products")
    op.drop_index("ix_products_deleted_at", table_name="products")
    op.drop_table("products")

    op.drop_index("ix_customers_merchant_id", table_name="customers")
    op.drop_index("ix_customers_merchant_email", table_name="customers")
    op.drop_index("ix_customers_merchant_country", table_name="customers")
    op.drop_index("ix_customers_deleted_at", table_name="customers")
    op.drop_table("customers")

    op.drop_index("ix_merchants_industry", table_name="merchants")
    op.drop_index("ix_merchants_deleted_at", table_name="merchants")
    op.drop_index("ix_merchants_country", table_name="merchants")
    op.drop_index("ix_merchants_business_size", table_name="merchants")
    op.drop_table("merchants")

    bind = op.get_bind()
    for enum_type in (
        report_type,
        review_sentiment,
        payment_status,
        payment_method,
        order_status,
        business_size,
    ):
        enum_type.drop(bind, checkfirst=True)
