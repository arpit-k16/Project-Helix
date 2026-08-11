from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.password_reset_token import PasswordResetToken
from app.repositories.base import BaseRepository, Pagination


class PasswordResetTokenRepository(BaseRepository[PasswordResetToken]):
    default_options = (joinedload(PasswordResetToken.user),)

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, PasswordResetToken)

    async def get_valid_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        token = (await self.filter({"token_hash": token_hash}, pagination=Pagination(limit=1)) or [None])[0]
        now = datetime.now(UTC)
        if token is None or token.expires_at <= now or token.used_at is not None or token.revoked_at is not None:
            return None
        return token
