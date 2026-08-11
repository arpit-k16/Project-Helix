from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin


class MerchantEmbedding(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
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
    embedding: Mapped[list[float]] = mapped_column(Vector(512), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    merchant: Mapped["Merchant"] = relationship(back_populates="embeddings", lazy="joined")
    workspace: Mapped["Workspace"] = relationship(back_populates="merchant_embeddings", lazy="joined")

    __table_args__ = (
        Index("ix_merchant_embeddings_workspace_generated_at", "workspace_id", "generated_at"),
        Index("ix_merchant_embeddings_merchant_generated_at", "merchant_id", "generated_at"),
        Index(
            "ix_merchant_embeddings_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )
