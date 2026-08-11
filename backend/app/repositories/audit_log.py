from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditAction, AuditLog
from app.repositories.base import BaseRepository, Pagination


class AuditLogRepository(BaseRepository[AuditLog]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, AuditLog)

    async def list_for_workspace(
        self,
        workspace_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[AuditLog]:
        return await self.filter({"workspace_id": workspace_id}, pagination=pagination, sort_by="created_at")

    async def list_by_action(
        self,
        workspace_id: UUID,
        action: AuditAction,
        pagination: Pagination | None = None,
    ) -> list[AuditLog]:
        return await self.filter(
            {"workspace_id": workspace_id, "action": action},
            pagination=pagination,
            sort_by="created_at",
        )
