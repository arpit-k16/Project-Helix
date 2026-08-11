from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.models.order import Order, OrderStatus
from app.repositories.base import BaseRepository, Pagination


class OrderRepository(BaseRepository[Order]):
    default_options = (
        joinedload(Order.merchant),
        joinedload(Order.customer),
        selectinload(Order.transactions),
        selectinload(Order.reviews),
    )

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Order)

    async def list_by_merchant(
        self,
        merchant_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[Order]:
        return await self.filter({"merchant_id": merchant_id}, pagination=pagination, sort_by="order_date")

    async def list_by_customer(
        self,
        customer_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[Order]:
        return await self.filter({"customer_id": customer_id}, pagination=pagination, sort_by="order_date")

    async def list_by_status(
        self,
        merchant_id: UUID,
        status: OrderStatus,
        pagination: Pagination | None = None,
    ) -> list[Order]:
        return await self.filter(
            {"merchant_id": merchant_id, "status": status},
            pagination=pagination,
            sort_by="order_date",
        )
