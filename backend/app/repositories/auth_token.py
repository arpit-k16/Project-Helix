from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.auth_token import RefreshToken, RefreshTokenFamily
from app.repositories.base import BaseRepository, Pagination


class RefreshTokenFamilyRepository(BaseRepository[RefreshTokenFamily]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, RefreshTokenFamily)

    async def revoke_family(self, family_id: UUID, *, reuse_detected: bool = False) -> bool:
        family = await self.get_by_id(family_id)
        if family is None:
            return False
        now = datetime.now(UTC)
        family.revoked_at = now
        if reuse_detected:
            family.reuse_detected_at = now
        await self.session.flush()
        return True


class RefreshTokenRepository(BaseRepository[RefreshToken]):
    default_options = (joinedload(RefreshToken.family), joinedload(RefreshToken.user))

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, RefreshToken)

    async def get_by_jti_hash(self, jti_hash: str) -> RefreshToken | None:
        results = await self.filter({"jti_hash": jti_hash}, pagination=Pagination(limit=1))
        return results[0] if results else None

    async def revoke_user_tokens(self, user_id: UUID) -> int:
        tokens = await self.filter({"user_id": user_id}, pagination=Pagination(limit=500))
        now = datetime.now(UTC)
        revoked = 0
        for token in tokens:
            if token.revoked_at is None:
                token.revoked_at = now
                revoked += 1
        await self.session.flush()
        return revoked
