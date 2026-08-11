from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.feature_evidence import FeatureEvidence
from app.repositories.base import BaseRepository, Pagination


class FeatureEvidenceRepository(BaseRepository[FeatureEvidence]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, FeatureEvidence)

    async def list_for_workspace(self, workspace_id: UUID) -> list[FeatureEvidence]:
        return await self.filter_for_workspace(workspace_id, pagination=Pagination(limit=500), sort_by="calculated_at")

    async def latest_for_feature(self, workspace_id: UUID, feature_name: str) -> FeatureEvidence | None:
        rows = await self.filter(
            {"workspace_id": workspace_id, "feature_name": feature_name},
            pagination=None,
            sort_by="calculated_at",
        )
        return rows[0] if rows else None
