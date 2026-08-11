from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin


class IngestionStage(StrEnum):
    UPLOAD = "upload"
    INSPECTION = "inspection"
    MAPPING = "mapping"
    VALIDATION = "validation"
    NORMALIZATION = "normalization"
    PERSISTENCE = "persistence"
    FINALIZATION = "finalization"


class IngestionStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    FAILED = "failed"
    COMPLETED = "completed"


class IngestionJob(UUIDMixin, TimestampMixin, Base):
    workspace_id: Mapped[UUID] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    data_source_id: Mapped[UUID] = mapped_column(ForeignKey("data_sources.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[IngestionStatus] = mapped_column(
        Enum(IngestionStatus, name="ingestion_status", values_callable=lambda enum: [e.value for e in enum]),
        nullable=False,
        server_default=IngestionStatus.PENDING.value,
    )
    stage: Mapped[IngestionStage | None] = mapped_column(
        Enum(IngestionStage, name="ingestion_stage", values_callable=lambda enum: [e.value for e in enum]),
        nullable=True,
    )
    progress: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    rows_processed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rows_failed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    __table_args__ = (
        Index("ix_ingestion_jobs_workspace_status", "workspace_id", "status"),
        Index("ix_ingestion_jobs_data_source", "data_source_id"),
    )
