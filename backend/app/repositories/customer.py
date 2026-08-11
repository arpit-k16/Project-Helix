from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.models.customer import Customer
from app.repositories.base import BaseRepository, Pagination


class CustomerRepository(BaseRepository[Customer]):
    default_options = (
        joinedload(Customer.merchant),
        selectinload(Customer.orders),
        selectinload(Customer.reviews),
    )

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Customer)

    async def get_by_customer_code(self, merchant_id: UUID, customer_code: str) -> Customer | None:
        results = await self.filter(
            {"merchant_id": merchant_id, "customer_code": customer_code},
            pagination=Pagination(limit=1),
        )
        return results[0] if results else None

    async def list_by_merchant(
        self,
        merchant_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[Customer]:
        return await self.filter({"merchant_id": merchant_id}, pagination=pagination)
