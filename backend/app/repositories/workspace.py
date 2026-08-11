from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.models.workspace import Workspace
from app.repositories.base import BaseRepository, Pagination


class WorkspaceRepository(BaseRepository[Workspace]):
    default_options = (
        joinedload(Workspace.owner),
        selectinload(Workspace.memberships),
    )

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Workspace)

    async def get_by_slug(self, slug: str) -> Workspace | None:
        results = await self.filter({"slug": slug.lower()}, pagination=Pagination(limit=1))
        return results[0] if results else None

    async def list_for_user(self, user_id: UUID, pagination: Pagination | None = None) -> list[Workspace]:
        return await self.filter({"owner_id": user_id}, pagination=pagination)
