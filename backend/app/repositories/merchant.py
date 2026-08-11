from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.merchant import Merchant
from app.repositories.base import BaseRepository, Pagination


class MerchantRepository(BaseRepository[Merchant]):
    default_options = (
        selectinload(Merchant.customers),
        selectinload(Merchant.products),
        selectinload(Merchant.orders),
    )

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Merchant)

    async def list_by_industry(self, industry: str, pagination: Pagination | None = None) -> list[Merchant]:
        return await self.filter({"industry": industry}, pagination=pagination)

    async def list_by_country(self, country: str, pagination: Pagination | None = None) -> list[Merchant]:
        return await self.filter({"country": country.upper()}, pagination=pagination)
