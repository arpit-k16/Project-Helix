from __future__ import annotations

from uuid import UUID

from app.db.transactions import AsyncTransactionManager
from app.domain.exceptions import MerchantNotFound, ValidationException
from app.repositories.base import Pagination
from app.repositories.merchant import MerchantRepository
from app.schemas.cbm import MerchantCreate, MerchantRead, MerchantUpdate
from app.services.base import ApplicationService, to_read_model


class MerchantService(ApplicationService):
    def __init__(
        self,
        merchants: MerchantRepository,
        transaction_manager: AsyncTransactionManager,
    ) -> None:
        super().__init__(transaction_manager)
        self.merchants = merchants

    async def create_merchant(self, payload: MerchantCreate, *, workspace_id: UUID | None = None) -> MerchantRead:
        async def operation() -> MerchantRead:
            if workspace_id is None:
                raise ValidationException("Workspace context is required")
            data = payload.model_dump()
            data["workspace_id"] = workspace_id
            data["country"] = payload.country.upper()
            data["currency"] = payload.currency.upper()
            entity = await self.merchants.create(data)
            return to_read_model(MerchantRead, entity)

        return await self._write(operation)

    async def get_merchant(self, merchant_id: UUID, *, workspace_id: UUID | None = None) -> MerchantRead:
        entity = (
            await self.merchants.get_by_id_for_workspace(merchant_id, workspace_id)
            if workspace_id is not None
            else await self.merchants.get_by_id(merchant_id)
        )
        if entity is None:
            raise MerchantNotFound("Merchant was not found")
        return to_read_model(MerchantRead, entity)

    async def list_merchants(
        self,
        pagination: Pagination | None = None,
        *,
        workspace_id: UUID | None = None,
    ) -> list[MerchantRead]:
        entities = (
            await self.merchants.filter_for_workspace(workspace_id, pagination=pagination)
            if workspace_id is not None
            else await self.merchants.get_all(pagination=pagination)
        )
        return [to_read_model(MerchantRead, entity) for entity in entities]

    async def update_merchant(self, merchant_id: UUID, payload: MerchantUpdate) -> MerchantRead:
        async def operation() -> MerchantRead:
            data = payload.model_dump(exclude_unset=True)
            if "country" in data and data["country"] is not None:
                data["country"] = data["country"].upper()
            if "currency" in data and data["currency"] is not None:
                data["currency"] = data["currency"].upper()
            entity = await self.merchants.update(merchant_id, data)
            if entity is None:
                raise MerchantNotFound("Merchant was not found")
            return to_read_model(MerchantRead, entity)

        return await self._write(operation)

    async def delete_merchant(self, merchant_id: UUID) -> bool:
        async def operation() -> bool:
            deleted = await self.merchants.soft_delete(merchant_id)
            if not deleted:
                raise MerchantNotFound("Merchant was not found")
            return deleted

        return await self._write(operation)
