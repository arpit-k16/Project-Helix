from __future__ import annotations

from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header
from fastapi.security import OAuth2PasswordBearer

from app.core.config import get_settings
from app.core.exceptions import AuthorizationError
from app.core.permissions import Permission
from app.core.security import decode_token
from app.dependencies.repositories import get_workspace_membership_repository, get_workspace_repository
from app.dependencies.services import get_auth_service, get_authorization_service
from app.models.user import User, UserRole
from app.models.workspace import Workspace
from app.models.workspace_membership import WorkspaceMembership
from app.repositories.workspace import WorkspaceRepository
from app.repositories.workspace_membership import WorkspaceMembershipRepository
from app.services.auth import AuthService
from app.services.authorization import AuthorizationService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{get_settings().api_v1_prefix}/auth/token")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> User:
    return await auth_service.authenticate_token(token)


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    if not current_user.is_active:
        raise AuthorizationError("Inactive account")
    return current_user


async def get_current_workspace(
    token: Annotated[str, Depends(oauth2_scheme)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    workspaces: Annotated[WorkspaceRepository, Depends(get_workspace_repository)],
    memberships: Annotated[WorkspaceMembershipRepository, Depends(get_workspace_membership_repository)],
    x_workspace_id: Annotated[str | None, Header(alias="X-Workspace-ID")] = None,
) -> Workspace:
    payload = decode_token(token)
    workspace_id = x_workspace_id or payload.get("workspace_id")
    if not workspace_id:
        raise AuthorizationError("Workspace context is required")
    workspace = await workspaces.get_by_id(UUID(str(workspace_id)))
    if workspace is None:
        raise AuthorizationError("Workspace access denied")
    membership = await memberships.get_membership(workspace.id, current_user.id)
    if membership is None:
        raise AuthorizationError("Workspace access denied")
    return workspace


async def get_current_membership(
    current_user: Annotated[User, Depends(get_current_active_user)],
    current_workspace: Annotated[Workspace, Depends(get_current_workspace)],
    authorization: Annotated[AuthorizationService, Depends(get_authorization_service)],
) -> WorkspaceMembership:
    return await authorization.get_membership(user=current_user, workspace_id=current_workspace.id)


def require_role(*roles: UserRole) -> Callable[..., object]:
    async def dependency(
        membership: Annotated[WorkspaceMembership, Depends(get_current_membership)],
    ) -> WorkspaceMembership:
        if membership.role not in roles:
            raise AuthorizationError("Insufficient role")
        return membership

    return dependency


def require_roles(*roles: UserRole) -> Callable[..., object]:
    return require_role(*roles)


def require_permission(permission: Permission) -> Callable[..., object]:
    async def dependency(
        membership: Annotated[WorkspaceMembership, Depends(get_current_membership)],
        authorization: Annotated[AuthorizationService, Depends(get_authorization_service)],
        current_user: Annotated[User, Depends(get_current_active_user)],
    ) -> WorkspaceMembership:
        return await authorization.require_permission(
            user=current_user,
            workspace_id=membership.workspace_id,
            permission=permission,
        )

    return dependency


def require_workspace_access() -> Callable[..., object]:
    async def dependency(
        membership: Annotated[WorkspaceMembership, Depends(get_current_membership)],
    ) -> WorkspaceMembership:
        return membership

    return dependency
