from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.data_source import DataSource
from app.repositories.base import BaseRepository


class DataSourceRepository(BaseRepository[DataSource]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, DataSource)

    async def get_by_hash(self, workspace_id: UUID, file_hash: str) -> DataSource | None:
        statement = select(DataSource).where(DataSource.workspace_id == workspace_id, DataSource.file_hash == file_hash)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def list_for_workspace(self, workspace_id: UUID) -> list[DataSource]:
        return await self.filter({"workspace_id": workspace_id})
