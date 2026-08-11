from __future__ import annotations

from enum import StrEnum
from uuid import UUID

from sqlalchemy import Enum, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin


class BusinessSize(StrEnum):
    MICRO = "micro"
    SMALL = "small"
    MID_MARKET = "mid_market"
    ENTERPRISE = "enterprise"


class Merchant(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    business_name: Mapped[str] = mapped_column(String(200), nullable=False)
    industry: Mapped[str] = mapped_column(String(120), nullable=False)
    country: Mapped[str] = mapped_column(String(2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    business_size: Mapped[BusinessSize] = mapped_column(
        Enum(
            BusinessSize,
            name="business_size",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
    )

    workspace: Mapped["Workspace"] = relationship(back_populates="merchants", lazy="joined")
    customers: Mapped[list["Customer"]] = relationship(
        back_populates="merchant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )
    products: Mapped[list["Product"]] = relationship(
        back_populates="merchant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )
    orders: Mapped[list["Order"]] = relationship(
        back_populates="merchant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )
    transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="merchant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )
    features: Mapped[list["MerchantFeature"]] = relationship(
        back_populates="merchant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )
    genomes: Mapped[list["MerchantGenome"]] = relationship(
        back_populates="merchant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )
    embeddings: Mapped[list["MerchantEmbedding"]] = relationship(
        back_populates="merchant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )
    simulation_runs: Mapped[list["SimulationRun"]] = relationship(
        back_populates="merchant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )
    ai_reports: Mapped[list["AIReport"]] = relationship(
        back_populates="merchant",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_merchants_industry", "industry"),
        Index("ix_merchants_workspace_industry", "workspace_id", "industry"),
        Index("ix_merchants_country", "country"),
        Index("ix_merchants_business_size", "business_size"),
    )
