from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin


class RefreshTokenFamily(UUIDMixin, TimestampMixin, Base):
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    workspace_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reuse_detected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(lazy="joined")
    workspace: Mapped["Workspace | None"] = relationship(lazy="joined")
    tokens: Mapped[list["RefreshToken"]] = relationship(
        back_populates="family",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_refresh_token_families_user_workspace", "user_id", "workspace_id"),
        Index("ix_refresh_token_families_revoked_at", "revoked_at"),
    )


class RefreshToken(UUIDMixin, TimestampMixin, Base):
    family_id: Mapped[UUID] = mapped_column(
        ForeignKey("refresh_token_families.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    jti_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rotated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    replaced_by_jti_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)
    is_used: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)

    family: Mapped[RefreshTokenFamily] = relationship(back_populates="tokens", lazy="joined")
    user: Mapped["User"] = relationship(back_populates="refresh_tokens", lazy="joined")

    __table_args__ = (
        Index("ix_refresh_tokens_user_expires_at", "user_id", "expires_at"),
        Index("ix_refresh_tokens_family_created_at", "family_id", "created_at"),
        Index("ix_refresh_tokens_revoked_at", "revoked_at"),
    )
