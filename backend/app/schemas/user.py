from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import EmailStr

from app.models.user import UserRole
from app.schemas.common import APIModel


class UserRead(APIModel):
    id: UUID
    email: EmailStr
    first_name: str
    last_name: str
    role: UserRole
    is_active: bool
    is_verified: bool
    last_login_at: datetime | None
    created_at: datetime
    updated_at: datetime
