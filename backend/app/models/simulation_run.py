from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin


class SimulationRun(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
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
    scenario: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    genome_before: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    genome_after: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    confidence: Mapped[Decimal] = mapped_column(Numeric(6, 5), nullable=False)

    merchant: Mapped["Merchant"] = relationship(back_populates="simulation_runs", lazy="joined")
    workspace: Mapped["Workspace"] = relationship(back_populates="simulation_runs", lazy="joined")

    __table_args__ = (
        CheckConstraint("confidence BETWEEN 0 AND 1", name="ck_simulation_runs_confidence_score"),
        Index("ix_simulation_runs_workspace_created_at", "workspace_id", "created_at"),
        Index("ix_simulation_runs_merchant_created_at", "merchant_id", "created_at"),
    )
