from __future__ import annotations

from uuid import UUID

from app.core.permissions import Permission, role_has_permission
from app.domain.exceptions import ValidationException
from app.models.user import User, UserRole
from app.models.workspace import Workspace
from app.models.workspace_membership import WorkspaceMembership
from app.repositories.workspace_membership import WorkspaceMembershipRepository


class AuthorizationService:
    def __init__(self, memberships: WorkspaceMembershipRepository) -> None:
        self.memberships = memberships

    async def get_membership(self, *, user: User, workspace_id: UUID) -> WorkspaceMembership:
        membership = await self.memberships.get_membership(workspace_id, user.id)
        if membership is None:
            raise ValidationException("Workspace access denied")
        return membership

    async def require_workspace_access(self, *, user: User, workspace: Workspace) -> WorkspaceMembership:
        return await self.get_membership(user=user, workspace_id=workspace.id)

    async def require_role(
        self,
        *,
        user: User,
        workspace_id: UUID,
        roles: tuple[UserRole, ...],
    ) -> WorkspaceMembership:
        membership = await self.get_membership(user=user, workspace_id=workspace_id)
        if membership.role not in roles:
            raise ValidationException("Insufficient role")
        return membership

    async def require_permission(
        self,
        *,
        user: User,
        workspace_id: UUID,
        permission: Permission,
    ) -> WorkspaceMembership:
        membership = await self.get_membership(user=user, workspace_id=workspace_id)
        if not role_has_permission(membership.role, permission):
            raise ValidationException("Insufficient permission")
        return membership
