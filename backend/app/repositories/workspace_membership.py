from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.workspace_membership import WorkspaceMembership
from app.repositories.base import BaseRepository, Pagination


class WorkspaceMembershipRepository(BaseRepository[WorkspaceMembership]):
    default_options = (
        joinedload(WorkspaceMembership.user),
        joinedload(WorkspaceMembership.workspace),
    )

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, WorkspaceMembership)

    async def get_membership(self, workspace_id: UUID, user_id: UUID) -> WorkspaceMembership | None:
        results = await self.filter(
            {"workspace_id": workspace_id, "user_id": user_id},
            pagination=Pagination(limit=1),
        )
        return results[0] if results else None

    async def list_for_user(
        self,
        user_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[WorkspaceMembership]:
        return await self.filter({"user_id": user_id}, pagination=pagination)

    async def list_for_workspace(
        self,
        workspace_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[WorkspaceMembership]:
        return await self.filter({"workspace_id": workspace_id}, pagination=pagination)
