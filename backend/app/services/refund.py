from __future__ import annotations

from uuid import UUID

from app.db.transactions import AsyncTransactionManager
from app.domain.exceptions import RefundNotFound, TransactionNotFound
from app.repositories.base import Pagination
from app.repositories.refund import RefundRepository
from app.repositories.transaction import TransactionRepository
from app.schemas.cbm import RefundCreate, RefundRead
from app.services.base import ApplicationService, to_read_model


class RefundService(ApplicationService):
    def __init__(
        self,
        refunds: RefundRepository,
        transactions: TransactionRepository,
        transaction_manager: AsyncTransactionManager,
    ) -> None:
        super().__init__(transaction_manager)
        self.refunds = refunds
        self.transactions = transactions

    async def create_refund(self, payload: RefundCreate, *, workspace_id: UUID) -> RefundRead:
        async def operation() -> RefundRead:
            if await self.transactions.get_by_id_for_workspace(payload.transaction_id, workspace_id) is None:
                raise TransactionNotFound("Transaction was not found")
            data = payload.model_dump()
            data["workspace_id"] = workspace_id
            entity = await self.refunds.create(data)
            return to_read_model(RefundRead, entity)

        return await self._write(operation)

    async def get_refund(self, refund_id: UUID) -> RefundRead:
        entity = await self.refunds.get_by_id(refund_id)
        if entity is None:
            raise RefundNotFound("Refund was not found")
        return to_read_model(RefundRead, entity)

    async def list_refunds(self, transaction_id: UUID, pagination: Pagination | None = None) -> list[RefundRead]:
        entities = await self.refunds.list_by_transaction(transaction_id, pagination)
        return [to_read_model(RefundRead, entity) for entity in entities]
