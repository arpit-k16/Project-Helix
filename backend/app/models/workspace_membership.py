from __future__ import annotations

from uuid import UUID

from sqlalchemy import Enum, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.user import UserRole


class WorkspaceMembership(UUIDMixin, TimestampMixin, Base):
    workspace_id: Mapped[UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role", values_callable=lambda enum: [item.value for item in enum]),
        nullable=False,
    )

    workspace: Mapped["Workspace"] = relationship(back_populates="memberships", lazy="joined")
    user: Mapped["User"] = relationship(back_populates="memberships", lazy="joined")

    __table_args__ = (
        UniqueConstraint("workspace_id", "user_id", name="uq_workspace_memberships_workspace_user"),
        Index("ix_workspace_memberships_user_workspace", "user_id", "workspace_id"),
        Index("ix_workspace_memberships_workspace_role", "workspace_id", "role"),
    )
