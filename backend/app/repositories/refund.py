from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.refund import Refund
from app.repositories.base import BaseRepository, Pagination


class RefundRepository(BaseRepository[Refund]):
    default_options = (joinedload(Refund.transaction),)

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Refund)

    async def list_by_transaction(
        self,
        transaction_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[Refund]:
        return await self.filter(
            {"transaction_id": transaction_id},
            pagination=pagination,
            sort_by="refund_date",
        )
