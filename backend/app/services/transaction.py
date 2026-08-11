from __future__ import annotations

from uuid import UUID

from app.db.transactions import AsyncTransactionManager
from app.domain.exceptions import MerchantNotFound, OrderNotFound, TransactionNotFound, ValidationException
from app.repositories.base import Pagination
from app.repositories.merchant import MerchantRepository
from app.repositories.order import OrderRepository
from app.repositories.transaction import TransactionRepository
from app.schemas.cbm import TransactionCreate, TransactionRead, TransactionUpdate
from app.services.base import ApplicationService, to_read_model


class TransactionService(ApplicationService):
    def __init__(
        self,
        transactions: TransactionRepository,
        merchants: MerchantRepository,
        orders: OrderRepository,
        transaction_manager: AsyncTransactionManager,
    ) -> None:
        super().__init__(transaction_manager)
        self.transactions = transactions
        self.merchants = merchants
        self.orders = orders

    async def create_transaction(self, payload: TransactionCreate, *, workspace_id: UUID) -> TransactionRead:
        async def operation() -> TransactionRead:
            if await self.merchants.get_by_id_for_workspace(payload.merchant_id, workspace_id) is None:
                raise MerchantNotFound("Merchant was not found")
            order = await self.orders.get_by_id_for_workspace(payload.order_id, workspace_id)
            if order is None:
                raise OrderNotFound("Order was not found")
            if order.merchant_id != payload.merchant_id:
                raise ValidationException("Order does not belong to this merchant")
            data = payload.model_dump()
            data["workspace_id"] = workspace_id
            entity = await self.transactions.create(data)
            return to_read_model(TransactionRead, entity)

        return await self._write(operation)

    async def get_transaction(self, transaction_id: UUID) -> TransactionRead:
        entity = await self.transactions.get_by_id(transaction_id)
        if entity is None:
            raise TransactionNotFound("Transaction was not found")
        return to_read_model(TransactionRead, entity)

    async def list_transactions(
        self,
        order_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[TransactionRead]:
        entities = await self.transactions.list_by_order(order_id, pagination)
        return [to_read_model(TransactionRead, entity) for entity in entities]

    async def update_transaction(
        self,
        transaction_id: UUID,
        payload: TransactionUpdate,
    ) -> TransactionRead:
        async def operation() -> TransactionRead:
            entity = await self.transactions.update(transaction_id, payload.model_dump(exclude_unset=True))
            if entity is None:
                raise TransactionNotFound("Transaction was not found")
            return to_read_model(TransactionRead, entity)

        return await self._write(operation)
