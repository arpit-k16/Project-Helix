from __future__ import annotations

from uuid import UUID

from app.db.transactions import AsyncTransactionManager
from app.domain.exceptions import CustomerNotFound, MerchantNotFound, OrderNotFound, ValidationException
from app.repositories.base import Pagination
from app.repositories.customer import CustomerRepository
from app.repositories.merchant import MerchantRepository
from app.repositories.order import OrderRepository
from app.schemas.cbm import OrderCreate, OrderRead, OrderUpdate
from app.services.base import ApplicationService, to_read_model


class OrderService(ApplicationService):
    def __init__(
        self,
        orders: OrderRepository,
        merchants: MerchantRepository,
        customers: CustomerRepository,
        transaction_manager: AsyncTransactionManager,
    ) -> None:
        super().__init__(transaction_manager)
        self.orders = orders
        self.merchants = merchants
        self.customers = customers

    async def create_order(self, payload: OrderCreate, *, workspace_id: UUID) -> OrderRead:
        async def operation() -> OrderRead:
            if await self.merchants.get_by_id_for_workspace(payload.merchant_id, workspace_id) is None:
                raise MerchantNotFound("Merchant was not found")
            customer = await self.customers.get_by_id_for_workspace(payload.customer_id, workspace_id)
            if customer is None:
                raise CustomerNotFound("Customer was not found")
            if customer.merchant_id != payload.merchant_id:
                raise ValidationException("Customer does not belong to this merchant")
            data = payload.model_dump()
            data["workspace_id"] = workspace_id
            entity = await self.orders.create(data)
            return to_read_model(OrderRead, entity)

        return await self._write(operation)

    async def get_order(self, order_id: UUID) -> OrderRead:
        entity = await self.orders.get_by_id(order_id)
        if entity is None:
            raise OrderNotFound("Order was not found")
        return to_read_model(OrderRead, entity)

    async def list_orders(
        self,
        merchant_id: UUID,
        *,
        workspace_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[OrderRead]:
        if await self.merchants.get_by_id_for_workspace(merchant_id, workspace_id) is None:
            raise MerchantNotFound("Merchant was not found")
        entities = await self.orders.filter_for_workspace(
            workspace_id,
            {"merchant_id": merchant_id},
            pagination=pagination,
            sort_by="order_date",
        )
        return [to_read_model(OrderRead, entity) for entity in entities]

    async def update_order(self, order_id: UUID, payload: OrderUpdate) -> OrderRead:
        async def operation() -> OrderRead:
            entity = await self.orders.update(order_id, payload.model_dump(exclude_unset=True))
            if entity is None:
                raise OrderNotFound("Order was not found")
            return to_read_model(OrderRead, entity)

        return await self._write(operation)
