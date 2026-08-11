from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import DateTime, Enum, ForeignKey, Index, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class FeatureJobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELED = "canceled"


class FeatureJob(UUIDMixin, TimestampMixin, Base):
    workspace_id: Mapped[UUID] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    requested_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    status: Mapped[FeatureJobStatus] = mapped_column(
        Enum(FeatureJobStatus, name="feature_job_status", values_callable=lambda e: [item.value for item in e]),
        nullable=False,
        index=True,
    )
    feature_name: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    feature_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    time_window: Mapped[str] = mapped_column(String(8), nullable=False)
    progress: Mapped[int] = mapped_column(nullable=False, default=0, server_default="0")
    features_processed: Mapped[int] = mapped_column(nullable=False, default=0, server_default="0")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    __table_args__ = (
        Index("ix_feature_jobs_workspace_status", "workspace_id", "status"),
        Index("ix_feature_jobs_workspace_feature", "workspace_id", "feature_name"),
    )
