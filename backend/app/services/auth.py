from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError
from app.core.security import (
    TokenType,
    create_token,
    decode_token,
    generate_secure_token,
    hash_password,
    hash_token_identifier,
    validate_password_strength,
    verify_password,
)
from app.db.transactions import AsyncTransactionManager
from app.domain.exceptions import ConflictException, ValidationException
from app.models.audit_log import AuditAction
from app.models.auth_token import RefreshToken, RefreshTokenFamily
from app.models.password_reset_token import PasswordResetToken
from app.models.user import User, UserRole
from app.models.workspace import Workspace
from app.models.workspace_membership import WorkspaceMembership
from app.repositories.auth_token import RefreshTokenFamilyRepository, RefreshTokenRepository
from app.repositories.password_reset_token import PasswordResetTokenRepository
from app.repositories.user import UserRepository
from app.repositories.workspace import WorkspaceRepository
from app.repositories.workspace_membership import WorkspaceMembershipRepository
from app.schemas.auth import (
    MembershipResponse,
    MessageResponse,
    TokenResponse,
    UserResponse,
    WorkspaceResponse,
)
from app.services.audit import AuditService
from app.services.base import ApplicationService, to_read_model
from app.services.password_reset_delivery import PasswordResetDeliveryService


class AuthService(ApplicationService):
    def __init__(
        self,
        *,
        users: UserRepository,
        workspaces: WorkspaceRepository,
        memberships: WorkspaceMembershipRepository,
        refresh_token_families: RefreshTokenFamilyRepository,
        refresh_tokens: RefreshTokenRepository,
        password_reset_tokens: PasswordResetTokenRepository,
        audit: AuditService,
        reset_delivery: PasswordResetDeliveryService,
        transaction_manager: AsyncTransactionManager,
    ) -> None:
        super().__init__(transaction_manager)
        self.users = users
        self.workspaces = workspaces
        self.memberships = memberships
        self.refresh_token_families = refresh_token_families
        self.refresh_tokens = refresh_tokens
        self.password_reset_tokens = password_reset_tokens
        self.audit = audit
        self.reset_delivery = reset_delivery

    async def register(
        self,
        *,
        email: str,
        password: str,
        first_name: str,
        last_name: str,
        workspace_name: str,
        workspace_slug: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> TokenResponse:
        async def operation() -> TokenResponse:
            normalized_email = self._normalize_email(email)
            normalized_slug = workspace_slug.lower()
            self._validate_password(password)
            if await self.users.get_by_email(normalized_email):
                raise ConflictException("A user with this email already exists")
            if await self.workspaces.get_by_slug(normalized_slug):
                raise ConflictException("Workspace slug is already in use")

            user = await self.users.create(
                {
                    "email": normalized_email,
                    "password_hash": hash_password(password),
                    "first_name": first_name,
                    "last_name": last_name,
                    "role": UserRole.OWNER,
                    "is_active": True,
                    "is_verified": False,
                }
            )
            workspace = await self.workspaces.create(
                {"name": workspace_name, "slug": normalized_slug, "owner_id": user.id}
            )
            membership = await self.memberships.create(
                {"workspace_id": workspace.id, "user_id": user.id, "role": UserRole.OWNER}
            )
            await self.audit.log(
                action=AuditAction.USER_CREATED,
                workspace_id=workspace.id,
                user_id=user.id,
                resource_type="user",
                resource_id=user.id,
                ip_address=ip_address,
                user_agent=user_agent,
            )
            await self.audit.log(
                action=AuditAction.MEMBERSHIP_CREATED,
                workspace_id=workspace.id,
                user_id=user.id,
                resource_type="workspace_membership",
                resource_id=membership.id,
                ip_address=ip_address,
                user_agent=user_agent,
            )
            return await self._issue_token_response(user, workspace, membership, ip_address, user_agent)

        return await self._write(operation)

    async def login(
        self,
        *,
        email: str,
        password: str,
        workspace_slug: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> TokenResponse:
        async def operation() -> TokenResponse:
            normalized_email = self._normalize_email(email)
            user = await self.users.get_by_email(normalized_email)
            if user is None or not user.is_active or not verify_password(password, user.password_hash):
                await self.audit.log(
                    action=AuditAction.LOGIN_FAILED,
                    ip_address=ip_address,
                    user_agent=user_agent,
                    metadata={"email_hash": hash_token_identifier(normalized_email)},
                )
                raise AuthenticationError("Invalid email or password")

            workspace, membership = await self._resolve_login_workspace(user, workspace_slug)
            user.last_login_at = datetime.now(UTC)
            await self.audit.log(
                action=AuditAction.LOGIN,
                workspace_id=workspace.id if workspace else None,
                user_id=user.id,
                ip_address=ip_address,
                user_agent=user_agent,
            )
            return await self._issue_token_response(user, workspace, membership, ip_address, user_agent)

        return await self._write(operation)

    async def refresh(
        self,
        *,
        refresh_token: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> TokenResponse:
        async def operation() -> TokenResponse:
            payload = self._decode_expected_token(refresh_token, TokenType.REFRESH)
            jti_hash = hash_token_identifier(str(payload["jti"]))
            token_record = await self.refresh_tokens.get_by_jti_hash(jti_hash)
            if token_record is None:
                raise AuthenticationError("Invalid refresh token")
            if token_record.is_used or token_record.rotated_at is not None:
                await self.refresh_token_families.revoke_family(token_record.family_id, reuse_detected=True)
                raise AuthenticationError("Invalid refresh token")
            if (
                token_record.revoked_at is not None
                or token_record.family.revoked_at is not None
                or token_record.expires_at <= datetime.now(UTC)
            ):
                raise AuthenticationError("Invalid refresh token")

            user = await self.users.get_active_by_id(token_record.user_id)
            if user is None:
                raise AuthenticationError("Invalid refresh token")
            workspace_id = self._optional_uuid(payload.get("workspace_id"))
            workspace = await self.workspaces.get_by_id(workspace_id) if workspace_id else None
            membership = (
                await self.memberships.get_membership(workspace.id, user.id)
                if workspace is not None
                else None
            )
            if workspace is not None and membership is None:
                raise AuthenticationError("Invalid refresh token")

            token_record.is_used = True
            token_record.rotated_at = datetime.now(UTC)
            response = await self._issue_token_response(
                user,
                workspace,
                membership,
                ip_address,
                user_agent,
                family=token_record.family,
            )
            token_record.replaced_by_jti_hash = hash_token_identifier(
                decode_token(response.refresh_token)["jti"]
            )
            return response

        return await self._write(operation)

    async def logout(self, *, refresh_token: str | None = None) -> MessageResponse:
        async def operation() -> MessageResponse:
            if refresh_token:
                payload = self._decode_expected_token(refresh_token, TokenType.REFRESH)
                token_record = await self.refresh_tokens.get_by_jti_hash(hash_token_identifier(str(payload["jti"])))
                if token_record:
                    token_record.revoked_at = datetime.now(UTC)
                    await self.refresh_token_families.revoke_family(token_record.family_id)
                    await self.audit.log(
                        action=AuditAction.LOGOUT,
                        workspace_id=self._optional_uuid(payload.get("workspace_id")),
                        user_id=token_record.user_id,
                    )
            return MessageResponse(message="Logged out")

        return await self._write(operation)

    async def authenticate_token(self, token: str) -> User:
        payload = self._decode_expected_token(token, TokenType.ACCESS)
        user = await self.users.get_active_by_id(UUID(str(payload["sub"])))
        if user is None:
            raise AuthenticationError("Invalid access token")
        return user

    async def change_password(
        self,
        *,
        user: User,
        current_password: str,
        new_password: str,
    ) -> MessageResponse:
        async def operation() -> MessageResponse:
            if not verify_password(current_password, user.password_hash):
                raise AuthenticationError("Invalid password")
            self._validate_password(new_password)
            user.password_hash = hash_password(new_password)
            await self.refresh_tokens.revoke_user_tokens(user.id)
            await self.audit.log(action=AuditAction.PASSWORD_CHANGED, user_id=user.id)
            return MessageResponse(message="Password changed")

        return await self._write(operation)

    async def forgot_password(
        self,
        *,
        email: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> MessageResponse:
        async def operation() -> MessageResponse:
            normalized_email = self._normalize_email(email)
            user = await self.users.get_by_email(normalized_email)
            if user and user.is_active:
                reset_token = generate_secure_token()
                settings = get_settings()
                await self.password_reset_tokens.create(
                    {
                        "user_id": user.id,
                        "token_hash": hash_token_identifier(reset_token),
                        "expires_at": datetime.now(UTC)
                        + timedelta(minutes=settings.password_reset_token_expire_minutes),
                        "requested_ip": ip_address,
                        "requested_user_agent": user_agent,
                    }
                )
                await self.reset_delivery.send_password_reset(email=normalized_email, token=reset_token)
            return MessageResponse(message="If an account exists, password reset instructions have been sent")

        return await self._write(operation)

    async def reset_password(self, *, token: str, new_password: str) -> MessageResponse:
        async def operation() -> MessageResponse:
            token_record = await self.password_reset_tokens.get_valid_by_hash(hash_token_identifier(token))
            if token_record is None:
                raise AuthenticationError("Invalid password reset token")
            self._validate_password(new_password)
            token_record.user.password_hash = hash_password(new_password)
            token_record.used_at = datetime.now(UTC)
            token_record.is_used = True
            await self.refresh_tokens.revoke_user_tokens(token_record.user_id)
            await self.audit.log(action=AuditAction.PASSWORD_RESET, user_id=token_record.user_id)
            return MessageResponse(message="Password reset complete")

        return await self._write(operation)

    async def deactivate_account(self, *, user_id: UUID) -> MessageResponse:
        async def operation() -> MessageResponse:
            user = await self.users.get_by_id(user_id)
            if user is None:
                raise ValidationException("User was not found")
            user.is_active = False
            await self.refresh_tokens.revoke_user_tokens(user.id)
            return MessageResponse(message="Account deactivated")

        return await self._write(operation)

    async def _issue_token_response(
        self,
        user: User,
        workspace: Workspace | None,
        membership: WorkspaceMembership | None,
        ip_address: str | None,
        user_agent: str | None,
        *,
        family: RefreshTokenFamily | None = None,
    ) -> TokenResponse:
        settings = get_settings()
        family_record = family or await self.refresh_token_families.create(
            {"user_id": user.id, "workspace_id": workspace.id if workspace else None}
        )
        refresh_jti = uuid4()
        access_token = create_token(
            subject=user.id,
            token_type=TokenType.ACCESS,
            expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
            workspace_id=workspace.id if workspace else None,
            role=membership.role.value if membership else user.role.value,
        )
        refresh_token = create_token(
            subject=user.id,
            token_type=TokenType.REFRESH,
            expires_delta=timedelta(minutes=settings.refresh_token_expire_minutes),
            jti=refresh_jti,
            workspace_id=workspace.id if workspace else None,
            role=membership.role.value if membership else user.role.value,
        )
        await self.refresh_tokens.create(
            {
                "family_id": family_record.id,
                "user_id": user.id,
                "jti_hash": hash_token_identifier(str(refresh_jti)),
                "expires_at": datetime.now(UTC)
                + timedelta(minutes=settings.refresh_token_expire_minutes),
                "ip_address": ip_address,
                "user_agent": user_agent,
            }
        )
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.access_token_expire_minutes * 60,
            user=to_read_model(UserResponse, user),
            workspace=to_read_model(WorkspaceResponse, workspace) if workspace else None,
            membership=to_read_model(MembershipResponse, membership) if membership else None,
        )

    async def _resolve_login_workspace(
        self,
        user: User,
        workspace_slug: str | None,
    ) -> tuple[Workspace | None, WorkspaceMembership | None]:
        memberships = await self.memberships.list_for_user(user.id)
        if not memberships:
            return None, None
        if workspace_slug:
            workspace = await self.workspaces.get_by_slug(workspace_slug)
            if workspace is None:
                raise AuthenticationError("Invalid email or password")
            membership = await self.memberships.get_membership(workspace.id, user.id)
            if membership is None:
                raise AuthenticationError("Invalid email or password")
            return workspace, membership
        membership = memberships[0]
        return membership.workspace, membership

    @staticmethod
    def _decode_expected_token(token: str, expected_type: TokenType) -> dict[str, object]:
        try:
            payload = decode_token(token)
            if payload.get("type") != expected_type.value or "sub" not in payload or "jti" not in payload:
                raise ValueError("Unexpected token type")
        except (TypeError, ValueError) as exc:
            raise AuthenticationError("Invalid token") from exc
        return payload

    @staticmethod
    def _normalize_email(email: str) -> str:
        return email.strip().lower()

    @staticmethod
    def _validate_password(password: str) -> None:
        try:
            validate_password_strength(password)
        except ValueError as exc:
            raise ValidationException(str(exc)) from exc

    @staticmethod
    def _optional_uuid(value: object) -> UUID | None:
        if value is None:
            return None
        return UUID(str(value))
