from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.review import Review
from app.repositories.base import BaseRepository, Pagination


class ReviewRepository(BaseRepository[Review]):
    default_options = (joinedload(Review.order), joinedload(Review.customer))

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Review)

    async def list_by_order(self, order_id: UUID, pagination: Pagination | None = None) -> list[Review]:
        return await self.filter({"order_id": order_id}, pagination=pagination, sort_by="review_date")

    async def list_by_customer(
        self,
        customer_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[Review]:
        return await self.filter(
            {"customer_id": customer_id},
            pagination=pagination,
            sort_by="review_date",
        )
