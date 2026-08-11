from __future__ import annotations

from uuid import UUID

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin


class Workspace(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    owner_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    owner: Mapped["User"] = relationship(
        back_populates="owned_workspaces",
        foreign_keys=[owner_id],
        lazy="joined",
    )
    memberships: Mapped[list["WorkspaceMembership"]] = relationship(
        back_populates="workspace",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )
    merchants: Mapped[list["Merchant"]] = relationship(back_populates="workspace", lazy="selectin")
    merchant_features: Mapped[list["MerchantFeature"]] = relationship(back_populates="workspace", lazy="selectin")
    merchant_genomes: Mapped[list["MerchantGenome"]] = relationship(back_populates="workspace", lazy="selectin")
    merchant_embeddings: Mapped[list["MerchantEmbedding"]] = relationship(back_populates="workspace", lazy="selectin")
    simulation_runs: Mapped[list["SimulationRun"]] = relationship(back_populates="workspace", lazy="selectin")
    ai_reports: Mapped[list["AIReport"]] = relationship(back_populates="workspace", lazy="selectin")

    __table_args__ = (
        Index("ix_workspaces_owner_slug", "owner_id", "slug"),
    )
