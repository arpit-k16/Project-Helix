from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin


class Customer(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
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
    customer_code: Mapped[str] = mapped_column(String(120), nullable=False)
    first_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    city: Mapped[str | None] = mapped_column(String(120), nullable=True)
    state: Mapped[str | None] = mapped_column(String(120), nullable=True)
    country: Mapped[str | None] = mapped_column(String(2), nullable=True)
    signup_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    merchant: Mapped["Merchant"] = relationship(back_populates="customers", lazy="joined")
    workspace: Mapped["Workspace"] = relationship(lazy="joined")
    orders: Mapped[list["Order"]] = relationship(back_populates="customer", lazy="selectin")
    reviews: Mapped[list["Review"]] = relationship(back_populates="customer", lazy="selectin")

    __table_args__ = (
        UniqueConstraint("merchant_id", "customer_code", name="uq_customers_merchant_customer_code"),
        Index("ix_customers_workspace_merchant", "workspace_id", "merchant_id"),
        Index("ix_customers_merchant_email", "merchant_id", "email"),
        Index("ix_customers_merchant_country", "merchant_id", "country"),
    )
