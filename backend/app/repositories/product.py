from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.product import Product
from app.repositories.base import BaseRepository, Pagination


class ProductRepository(BaseRepository[Product]):
    default_options = (joinedload(Product.merchant),)

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Product)

    async def get_by_sku(self, merchant_id: UUID, sku: str) -> Product | None:
        results = await self.filter(
            {"merchant_id": merchant_id, "sku": sku},
            pagination=Pagination(limit=1),
        )
        return results[0] if results else None

    async def list_active_by_merchant(
        self,
        merchant_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[Product]:
        return await self.filter({"merchant_id": merchant_id, "active": True}, pagination=pagination)
