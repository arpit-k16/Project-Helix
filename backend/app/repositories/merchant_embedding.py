from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.merchant_embedding import MerchantEmbedding
from app.repositories.base import BaseRepository, Pagination


class MerchantEmbeddingRepository(BaseRepository[MerchantEmbedding]):
    default_options = (joinedload(MerchantEmbedding.merchant),)

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, MerchantEmbedding)

    async def get_latest_for_merchant(self, merchant_id: UUID) -> MerchantEmbedding | None:
        results = await self.filter(
            {"merchant_id": merchant_id},
            pagination=Pagination(limit=1),
            sort_by="generated_at",
        )
        return results[0] if results else None

    async def list_by_merchant(
        self,
        merchant_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[MerchantEmbedding]:
        return await self.filter(
            {"merchant_id": merchant_id},
            pagination=pagination,
            sort_by="generated_at",
        )
