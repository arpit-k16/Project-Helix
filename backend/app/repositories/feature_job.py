from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.feature_job import FeatureJob
from app.repositories.base import BaseRepository, Pagination


class FeatureJobRepository(BaseRepository[FeatureJob]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, FeatureJob)

    async def list_for_workspace(self, workspace_id: UUID) -> list[FeatureJob]:
        return await self.filter({"workspace_id": workspace_id}, pagination=Pagination(limit=500), sort_by="created_at")

    async def get_by_id_for_workspace(self, entity_id: UUID, workspace_id: UUID) -> FeatureJob | None:
        return await super().get_by_id_for_workspace(entity_id, workspace_id)
