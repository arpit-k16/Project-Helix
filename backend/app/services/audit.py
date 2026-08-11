from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from app.models.audit_log import AuditAction, AuditLog
from app.repositories.audit_log import AuditLogRepository


class AuditService:
    def __init__(self, audit_logs: AuditLogRepository) -> None:
        self.audit_logs = audit_logs

    async def log(
        self,
        *,
        action: AuditAction,
        workspace_id: UUID | None = None,
        user_id: UUID | None = None,
        resource_type: str | None = None,
        resource_id: UUID | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        metadata: dict[str, object] | None = None,
    ) -> AuditLog:
        return await self.audit_logs.create(
            {
                "action": action,
                "workspace_id": workspace_id,
                "user_id": user_id,
                "resource_type": resource_type,
                "resource_id": resource_id,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "event_metadata": metadata or {},
                "created_at": datetime.now(UTC),
            }
        )
