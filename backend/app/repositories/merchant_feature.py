from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.merchant_feature import MerchantFeature
from app.repositories.base import BaseRepository, Pagination


class MerchantFeatureRepository(BaseRepository[MerchantFeature]):
    default_options = (joinedload(MerchantFeature.merchant),)

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, MerchantFeature)

    async def list_by_merchant(
        self,
        merchant_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[MerchantFeature]:
        return await self.filter(
            {"merchant_id": merchant_id},
            pagination=pagination,
            sort_by="generated_at",
        )

    async def list_by_feature_name(
        self,
        feature_name: str,
        pagination: Pagination | None = None,
    ) -> list[MerchantFeature]:
        return await self.filter(
            {"feature_name": feature_name},
            pagination=pagination,
            sort_by="generated_at",
        )
