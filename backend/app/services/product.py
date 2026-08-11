from __future__ import annotations

from uuid import UUID

from app.db.transactions import AsyncTransactionManager
from app.domain.exceptions import ConflictException, MerchantNotFound, ProductNotFound
from app.repositories.base import Pagination
from app.repositories.merchant import MerchantRepository
from app.repositories.product import ProductRepository
from app.schemas.cbm import ProductCreate, ProductRead, ProductUpdate
from app.services.base import ApplicationService, to_read_model


class ProductService(ApplicationService):
    def __init__(
        self,
        products: ProductRepository,
        merchants: MerchantRepository,
        transaction_manager: AsyncTransactionManager,
    ) -> None:
        super().__init__(transaction_manager)
        self.products = products
        self.merchants = merchants

    async def create_product(self, payload: ProductCreate, *, workspace_id: UUID) -> ProductRead:
        async def operation() -> ProductRead:
            if await self.merchants.get_by_id_for_workspace(payload.merchant_id, workspace_id) is None:
                raise MerchantNotFound("Merchant was not found")
            if await self.products.get_by_sku(payload.merchant_id, payload.sku):
                raise ConflictException("SKU already exists for this merchant")
            data = payload.model_dump()
            data["workspace_id"] = workspace_id
            entity = await self.products.create(data)
            return to_read_model(ProductRead, entity)

        return await self._write(operation)

    async def get_product(self, product_id: UUID) -> ProductRead:
        entity = await self.products.get_by_id(product_id)
        if entity is None:
            raise ProductNotFound("Product was not found")
        return to_read_model(ProductRead, entity)

    async def list_products(
        self,
        merchant_id: UUID,
        *,
        workspace_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[ProductRead]:
        if await self.merchants.get_by_id_for_workspace(merchant_id, workspace_id) is None:
            raise MerchantNotFound("Merchant was not found")
        entities = await self.products.filter_for_workspace(
            workspace_id,
            {"merchant_id": merchant_id},
            pagination=pagination,
        )
        return [to_read_model(ProductRead, entity) for entity in entities]

    async def update_product(self, product_id: UUID, payload: ProductUpdate) -> ProductRead:
        async def operation() -> ProductRead:
            entity = await self.products.update(product_id, payload.model_dump(exclude_unset=True))
            if entity is None:
                raise ProductNotFound("Product was not found")
            return to_read_model(ProductRead, entity)

        return await self._write(operation)

    async def delete_product(self, product_id: UUID) -> bool:
        async def operation() -> bool:
            deleted = await self.products.soft_delete(product_id)
            if not deleted:
                raise ProductNotFound("Product was not found")
            return deleted

        return await self._write(operation)
