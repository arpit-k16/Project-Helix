from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin


class Product(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
    merchant_id: Mapped[UUID] = mapped_column(
        ForeignKey("merchants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sku: Mapped[str] = mapped_column(String(120), nullable=False)
    product_name: Mapped[str] = mapped_column(String(240), nullable=False)
    category: Mapped[str | None] = mapped_column(String(160), nullable=True)
    price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    inventory_quantity: Mapped[int] = mapped_column(default=0, server_default="0", nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)

    merchant: Mapped["Merchant"] = relationship(back_populates="products", lazy="joined")
    workspace: Mapped["Workspace"] = relationship(lazy="joined")

    __table_args__ = (
        UniqueConstraint("merchant_id", "sku", name="uq_products_merchant_sku"),
        CheckConstraint("price >= 0", name="ck_products_price_non_negative"),
        CheckConstraint("cost IS NULL OR cost >= 0", name="ck_products_cost_non_negative"),
        CheckConstraint(
            "inventory_quantity >= 0",
            name="ck_products_inventory_quantity_non_negative",
        ),
        Index("ix_products_merchant_category", "merchant_id", "category"),
        Index("ix_products_workspace_merchant", "workspace_id", "merchant_id"),
        Index("ix_products_merchant_active", "merchant_id", "active"),
    )
