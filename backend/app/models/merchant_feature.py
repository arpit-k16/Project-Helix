from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin


class MerchantFeature(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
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
    feature_name: Mapped[str] = mapped_column(String(160), nullable=False)
    feature_value: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    merchant: Mapped["Merchant"] = relationship(back_populates="features", lazy="joined")
    workspace: Mapped["Workspace"] = relationship(back_populates="merchant_features", lazy="joined")

    __table_args__ = (
        UniqueConstraint(
            "merchant_id",
            "feature_name",
            "generated_at",
            name="uq_merchant_features_merchant_feature_generated_at",
        ),
        Index("ix_merchant_features_workspace_generated_at", "workspace_id", "generated_at"),
        Index("ix_merchant_features_merchant_generated_at", "merchant_id", "generated_at"),
        Index("ix_merchant_features_feature_generated_at", "feature_name", "generated_at"),
    )
