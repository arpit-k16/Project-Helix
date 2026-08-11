from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import EmailStr, Field

from app.models.user import UserRole
from app.schemas.common import APIModel
from app.schemas.user import UserRead


class RegisterRequest(APIModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    first_name: str = Field(min_length=1, max_length=120)
    last_name: str = Field(min_length=1, max_length=120)
    workspace_name: str = Field(min_length=1, max_length=160)
    workspace_slug: str = Field(min_length=3, max_length=120, pattern=r"^[a-z0-9][a-z0-9-]*[a-z0-9]$")


class LoginRequest(APIModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    workspace_slug: str | None = Field(default=None, min_length=3, max_length=120)


class RefreshTokenRequest(APIModel):
    refresh_token: str = Field(min_length=1)


class ChangePasswordRequest(APIModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


class ForgotPasswordRequest(APIModel):
    email: EmailStr


class ResetPasswordRequest(APIModel):
    token: str = Field(min_length=1)
    new_password: str = Field(min_length=12, max_length=128)


class WorkspaceResponse(APIModel):
    id: UUID
    name: str
    slug: str
    owner_id: UUID
    created_at: datetime
    updated_at: datetime


class MembershipResponse(APIModel):
    id: UUID
    workspace_id: UUID
    user_id: UUID
    role: UserRole
    created_at: datetime
    updated_at: datetime


class UserResponse(UserRead):
    memberships: list[MembershipResponse] = Field(default_factory=list)


class TokenResponse(APIModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse
    workspace: WorkspaceResponse | None = None
    membership: MembershipResponse | None = None


class MessageResponse(APIModel):
    message: str


TokenPair = TokenResponse
