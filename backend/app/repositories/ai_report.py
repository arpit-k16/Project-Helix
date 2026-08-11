from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.ai_report import AIReport, ReportType
from app.repositories.base import BaseRepository, Pagination


class AIReportRepository(BaseRepository[AIReport]):
    default_options = (joinedload(AIReport.merchant),)

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, AIReport)

    async def list_by_merchant(
        self,
        merchant_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[AIReport]:
        return await self.filter(
            {"merchant_id": merchant_id},
            pagination=pagination,
            sort_by="created_at",
        )

    async def list_by_type(
        self,
        merchant_id: UUID,
        report_type: ReportType,
        pagination: Pagination | None = None,
    ) -> list[AIReport]:
        return await self.filter(
            {"merchant_id": merchant_id, "report_type": report_type},
            pagination=pagination,
            sort_by="created_at",
        )
