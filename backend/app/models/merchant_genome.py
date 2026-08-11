from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin


class MerchantGenome(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    merchant_id: Mapped[UUID] = mapped_column(
        ForeignKey("merchants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    growth: Mapped[Decimal] = mapped_column(Numeric(8, 5), nullable=False)
    cash_flow: Mapped[Decimal] = mapped_column(Numeric(8, 5), nullable=False)
    customer: Mapped[Decimal] = mapped_column(Numeric(8, 5), nullable=False)
    operations: Mapped[Decimal] = mapped_column(Numeric(8, 5), nullable=False)
    risk: Mapped[Decimal] = mapped_column(Numeric(8, 5), nullable=False)
    adaptability: Mapped[Decimal] = mapped_column(Numeric(8, 5), nullable=False)
    fitness: Mapped[Decimal] = mapped_column(Numeric(8, 5), nullable=False)
    confidence: Mapped[Decimal] = mapped_column(Numeric(6, 5), nullable=False)
    genome_version: Mapped[str] = mapped_column(String(40), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    merchant: Mapped["Merchant"] = relationship(back_populates="genomes", lazy="joined")
    workspace: Mapped["Workspace"] = relationship(back_populates="merchant_genomes", lazy="joined")

    __table_args__ = (
        CheckConstraint("growth BETWEEN 0 AND 1", name="ck_merchant_genomes_growth_score"),
        CheckConstraint("cash_flow BETWEEN 0 AND 1", name="ck_merchant_genomes_cash_flow_score"),
        CheckConstraint("customer BETWEEN 0 AND 1", name="ck_merchant_genomes_customer_score"),
        CheckConstraint("operations BETWEEN 0 AND 1", name="ck_merchant_genomes_operations_score"),
        CheckConstraint("risk BETWEEN 0 AND 1", name="ck_merchant_genomes_risk_score"),
        CheckConstraint("adaptability BETWEEN 0 AND 1", name="ck_merchant_genomes_adaptability_score"),
        CheckConstraint("fitness BETWEEN 0 AND 1", name="ck_merchant_genomes_fitness_score"),
        CheckConstraint("confidence BETWEEN 0 AND 1", name="ck_merchant_genomes_confidence_score"),
        UniqueConstraint(
            "merchant_id",
            "genome_version",
            "generated_at",
            name="uq_merchant_genomes_merchant_version_generated_at",
        ),
        Index("ix_merchant_genomes_workspace_generated_at", "workspace_id", "generated_at"),
        Index("ix_merchant_genomes_merchant_generated_at", "merchant_id", "generated_at"),
        Index("ix_merchant_genomes_version_generated_at", "genome_version", "generated_at"),
    )
