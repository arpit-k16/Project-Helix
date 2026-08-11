from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin


class Refund(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    transaction_id: Mapped[UUID] = mapped_column(
        ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    refund_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    refund_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    refund_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    transaction: Mapped["Transaction"] = relationship(back_populates="refunds", lazy="joined")
    workspace: Mapped["Workspace"] = relationship(lazy="joined")

    __table_args__ = (
        CheckConstraint("refund_amount > 0", name="ck_refunds_refund_amount_positive"),
        Index("ix_refunds_workspace_refund_date", "workspace_id", "refund_date"),
        Index("ix_refunds_transaction_refund_date", "transaction_id", "refund_date"),
    )
