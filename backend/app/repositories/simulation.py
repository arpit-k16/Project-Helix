from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.simulation_run import SimulationRun
from app.repositories.base import BaseRepository, Pagination


class SimulationRepository(BaseRepository[SimulationRun]):
    default_options = (joinedload(SimulationRun.merchant),)

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, SimulationRun)

    async def list_by_merchant(
        self,
        merchant_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[SimulationRun]:
        return await self.filter(
            {"merchant_id": merchant_id},
            pagination=pagination,
            sort_by="created_at",
        )
