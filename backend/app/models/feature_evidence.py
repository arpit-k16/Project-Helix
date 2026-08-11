from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import DateTime, Enum, ForeignKey, Index, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class FeatureEvidenceStatus(StrEnum):
    AVAILABLE = "AVAILABLE"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    UNAVAILABLE = "UNAVAILABLE"
    INVALID = "INVALID"


class FeatureEvidence(UUIDMixin, TimestampMixin, Base):
    workspace_id: Mapped[UUID] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    feature_name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    feature_version: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    domain: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    value: Mapped[float | None] = mapped_column(Numeric(18, 6), nullable=True)
    status: Mapped[FeatureEvidenceStatus] = mapped_column(
        Enum(FeatureEvidenceStatus, name="feature_evidence_status", values_callable=lambda e: [item.value for item in e]),
        nullable=False,
        index=True,
    )
    confidence: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    sample_size: Mapped[int] = mapped_column(nullable=False, default=0, server_default="0")
    data_completeness: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False, default=0.0, server_default="0")
    historical_coverage: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False, default=0.0, server_default="0")
    time_window: Mapped[str] = mapped_column(String(8), nullable=False, index=True)
    source_entities: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    required_fields: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    formula: Mapped[str] = mapped_column(Text, nullable=False)
    limitations: Mapped[str] = mapped_column(Text, nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    data_quality_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    __table_args__ = (
        Index("ix_feature_evidence_workspace_feature_time", "workspace_id", "feature_name", "time_window"),
        Index("ix_feature_evidence_workspace_calculated_at", "workspace_id", "calculated_at"),
    )
