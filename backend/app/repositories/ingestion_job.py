from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.ingestion_job import IngestionJob
from app.repositories.base import BaseRepository


class IngestionJobRepository(BaseRepository[IngestionJob]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, IngestionJob)

    async def list_for_data_source(self, data_source_id: UUID) -> list[IngestionJob]:
        return await self.filter({"data_source_id": data_source_id})

    async def list_for_workspace(self, workspace_id: UUID) -> list[IngestionJob]:
        return await self.filter({"workspace_id": workspace_id})
