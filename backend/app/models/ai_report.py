from __future__ import annotations

from enum import StrEnum
from uuid import UUID

from sqlalchemy import Enum, ForeignKey, Index, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin


class ReportType(StrEnum):
    EXECUTIVE_SUMMARY = "executive_summary"
    RISK_ASSESSMENT = "risk_assessment"
    GROWTH_DIAGNOSTIC = "growth_diagnostic"
    OPERATIONS_REVIEW = "operations_review"
    CASH_FLOW_REVIEW = "cash_flow_review"


class AIReport(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "ai_reports"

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
    report_type: Mapped[ReportType] = mapped_column(
        Enum(
            ReportType,
            name="report_type",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
    )
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False)
    recommendations: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False)

    merchant: Mapped["Merchant"] = relationship(back_populates="ai_reports", lazy="joined")
    workspace: Mapped["Workspace"] = relationship(back_populates="ai_reports", lazy="joined")

    __table_args__ = (
        Index("ix_ai_reports_workspace_created_at", "workspace_id", "created_at"),
        Index("ix_ai_reports_merchant_created_at", "merchant_id", "created_at"),
        Index("ix_ai_reports_merchant_report_type", "merchant_id", "report_type"),
    )
