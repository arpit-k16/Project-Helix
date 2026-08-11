from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.models.transaction import PaymentStatus, Transaction
from app.repositories.base import BaseRepository, Pagination


class TransactionRepository(BaseRepository[Transaction]):
    default_options = (
        joinedload(Transaction.merchant),
        joinedload(Transaction.order),
        selectinload(Transaction.refunds),
    )

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Transaction)

    async def list_by_order(
        self,
        order_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[Transaction]:
        return await self.filter({"order_id": order_id}, pagination=pagination, sort_by="transaction_date")

    async def list_by_status(
        self,
        merchant_id: UUID,
        payment_status: PaymentStatus,
        pagination: Pagination | None = None,
    ) -> list[Transaction]:
        return await self.filter(
            {"merchant_id": merchant_id, "payment_status": payment_status},
            pagination=pagination,
            sort_by="transaction_date",
        )
