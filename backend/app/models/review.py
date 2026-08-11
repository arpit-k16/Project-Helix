from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Index, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin


class ReviewSentiment(StrEnum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    MIXED = "mixed"


class Review(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    customer_id: Mapped[UUID] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    rating: Mapped[int] = mapped_column(nullable=False)
    sentiment: Mapped[ReviewSentiment | None] = mapped_column(
        Enum(
            ReviewSentiment,
            name="review_sentiment",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=True,
    )
    review_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    review_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    order: Mapped["Order"] = relationship(back_populates="reviews", lazy="joined")
    customer: Mapped["Customer"] = relationship(back_populates="reviews", lazy="joined")
    workspace: Mapped["Workspace"] = relationship(lazy="joined")

    __table_args__ = (
        UniqueConstraint("order_id", "customer_id", name="uq_reviews_order_customer"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="ck_reviews_rating_between_1_and_5"),
        Index("ix_reviews_workspace_review_date", "workspace_id", "review_date"),
        Index("ix_reviews_customer_review_date", "customer_id", "review_date"),
        Index("ix_reviews_order_review_date", "order_id", "review_date"),
    )
