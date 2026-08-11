from __future__ import annotations

from uuid import UUID

from app.db.transactions import AsyncTransactionManager
from app.domain.exceptions import ConflictException, CustomerNotFound, MerchantNotFound
from app.repositories.base import Pagination
from app.repositories.customer import CustomerRepository
from app.repositories.merchant import MerchantRepository
from app.schemas.cbm import CustomerCreate, CustomerRead, CustomerUpdate
from app.services.base import ApplicationService, to_read_model


class CustomerService(ApplicationService):
    def __init__(
        self,
        customers: CustomerRepository,
        merchants: MerchantRepository,
        transaction_manager: AsyncTransactionManager,
    ) -> None:
        super().__init__(transaction_manager)
        self.customers = customers
        self.merchants = merchants

    async def create_customer(self, payload: CustomerCreate, *, workspace_id: UUID) -> CustomerRead:
        async def operation() -> CustomerRead:
            if await self.merchants.get_by_id_for_workspace(payload.merchant_id, workspace_id) is None:
                raise MerchantNotFound("Merchant was not found")
            if await self.customers.get_by_customer_code(payload.merchant_id, payload.customer_code):
                raise ConflictException("Customer code already exists for this merchant")
            data = payload.model_dump(exclude_none=True)
            data["workspace_id"] = workspace_id
            if data.get("country"):
                data["country"] = data["country"].upper()
            entity = await self.customers.create(data)
            return to_read_model(CustomerRead, entity)

        return await self._write(operation)

    async def get_customer(self, customer_id: UUID) -> CustomerRead:
        entity = await self.customers.get_by_id(customer_id)
        if entity is None:
            raise CustomerNotFound("Customer was not found")
        return to_read_model(CustomerRead, entity)

    async def list_customers(
        self,
        merchant_id: UUID,
        *,
        workspace_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[CustomerRead]:
        if await self.merchants.get_by_id_for_workspace(merchant_id, workspace_id) is None:
            raise MerchantNotFound("Merchant was not found")
        entities = await self.customers.filter_for_workspace(
            workspace_id,
            {"merchant_id": merchant_id},
            pagination=pagination,
        )
        return [to_read_model(CustomerRead, entity) for entity in entities]

    async def update_customer(self, customer_id: UUID, payload: CustomerUpdate) -> CustomerRead:
        async def operation() -> CustomerRead:
            data = payload.model_dump(exclude_unset=True)
            if data.get("country"):
                data["country"] = data["country"].upper()
            entity = await self.customers.update(customer_id, data)
            if entity is None:
                raise CustomerNotFound("Customer was not found")
            return to_read_model(CustomerRead, entity)

        return await self._write(operation)

    async def delete_customer(self, customer_id: UUID) -> bool:
        async def operation() -> bool:
            deleted = await self.customers.soft_delete(customer_id)
            if not deleted:
                raise CustomerNotFound("Customer was not found")
            return deleted

        return await self._write(operation)
