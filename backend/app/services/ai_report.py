from __future__ import annotations

from uuid import UUID

from app.db.transactions import AsyncTransactionManager
from app.domain.exceptions import AIReportNotFound, MerchantNotFound
from app.repositories.ai_report import AIReportRepository
from app.repositories.base import Pagination
from app.repositories.merchant import MerchantRepository
from app.schemas.cbm import AIReportCreate, AIReportRead
from app.services.base import ApplicationService, to_read_model


class AIReportService(ApplicationService):
    def __init__(
        self,
        reports: AIReportRepository,
        merchants: MerchantRepository,
        transaction_manager: AsyncTransactionManager,
    ) -> None:
        super().__init__(transaction_manager)
        self.reports = reports
        self.merchants = merchants

    async def create_report(self, payload: AIReportCreate, *, workspace_id: UUID) -> AIReportRead:
        async def operation() -> AIReportRead:
            if await self.merchants.get_by_id_for_workspace(payload.merchant_id, workspace_id) is None:
                raise MerchantNotFound("Merchant was not found")
            data = payload.model_dump()
            data["workspace_id"] = workspace_id
            entity = await self.reports.create(data)
            return to_read_model(AIReportRead, entity)

        return await self._write(operation)

    async def get_report(self, report_id: UUID) -> AIReportRead:
        entity = await self.reports.get_by_id(report_id)
        if entity is None:
            raise AIReportNotFound("AI report was not found")
        return to_read_model(AIReportRead, entity)

    async def list_reports(
        self,
        merchant_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[AIReportRead]:
        entities = await self.reports.list_by_merchant(merchant_id, pagination)
        return [to_read_model(AIReportRead, entity) for entity in entities]
