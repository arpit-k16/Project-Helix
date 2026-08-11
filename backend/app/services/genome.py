from __future__ import annotations

from uuid import UUID

from app.db.transactions import AsyncTransactionManager
from app.domain.exceptions import GenomeNotFound, MerchantNotFound
from app.repositories.base import Pagination
from app.repositories.merchant import MerchantRepository
from app.repositories.merchant_embedding import MerchantEmbeddingRepository
from app.repositories.merchant_feature import MerchantFeatureRepository
from app.repositories.merchant_genome import MerchantGenomeRepository
from app.schemas.cbm import (
    MerchantEmbeddingCreate,
    MerchantEmbeddingRead,
    MerchantFeatureCreate,
    MerchantFeatureRead,
    MerchantGenomeCreate,
    MerchantGenomeRead,
)
from app.services.base import ApplicationService, to_read_model


class GenomeService(ApplicationService):
    def __init__(
        self,
        genomes: MerchantGenomeRepository,
        features: MerchantFeatureRepository,
        embeddings: MerchantEmbeddingRepository,
        merchants: MerchantRepository,
        transaction_manager: AsyncTransactionManager,
    ) -> None:
        super().__init__(transaction_manager)
        self.genomes = genomes
        self.features = features
        self.embeddings = embeddings
        self.merchants = merchants

    async def create_genome(self, payload: MerchantGenomeCreate, *, workspace_id: UUID) -> MerchantGenomeRead:
        return await self.store_genome(payload, workspace_id=workspace_id)

    async def store_genome(self, payload: MerchantGenomeCreate, *, workspace_id: UUID) -> MerchantGenomeRead:
        async def operation() -> MerchantGenomeRead:
            if await self.merchants.get_by_id_for_workspace(payload.merchant_id, workspace_id) is None:
                raise MerchantNotFound("Merchant was not found")
            data = payload.model_dump(exclude_none=True)
            data["workspace_id"] = workspace_id
            entity = await self.genomes.create(data)
            return to_read_model(MerchantGenomeRead, entity)

        return await self._write(operation)

    async def get_latest_genome(self, merchant_id: UUID, *, workspace_id: UUID | None = None) -> MerchantGenomeRead:
        entity = await self.genomes.get_latest_for_merchant(merchant_id)
        if entity is not None and workspace_id is not None and entity.workspace_id != workspace_id:
            entity = None
        if entity is None:
            raise GenomeNotFound("Genome was not found")
        return to_read_model(MerchantGenomeRead, entity)

    async def list_genomes(
        self,
        merchant_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[MerchantGenomeRead]:
        entities = await self.genomes.list_by_merchant(merchant_id, pagination)
        return [to_read_model(MerchantGenomeRead, entity) for entity in entities]

    async def get_genome_history(
        self,
        merchant_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[MerchantGenomeRead]:
        return await self.list_genomes(merchant_id, pagination)

    async def delete_genome(self, genome_id: UUID) -> bool:
        async def operation() -> bool:
            deleted = await self.genomes.soft_delete(genome_id)
            if not deleted:
                raise GenomeNotFound("Genome was not found")
            return deleted

        return await self._write(operation)

    async def store_feature(self, payload: MerchantFeatureCreate, *, workspace_id: UUID) -> MerchantFeatureRead:
        async def operation() -> MerchantFeatureRead:
            if await self.merchants.get_by_id_for_workspace(payload.merchant_id, workspace_id) is None:
                raise MerchantNotFound("Merchant was not found")
            data = payload.model_dump(exclude_none=True)
            data["workspace_id"] = workspace_id
            entity = await self.features.create(data)
            return to_read_model(MerchantFeatureRead, entity)

        return await self._write(operation)

    async def store_embedding(self, payload: MerchantEmbeddingCreate, *, workspace_id: UUID) -> MerchantEmbeddingRead:
        async def operation() -> MerchantEmbeddingRead:
            if await self.merchants.get_by_id_for_workspace(payload.merchant_id, workspace_id) is None:
                raise MerchantNotFound("Merchant was not found")
            data = payload.model_dump(exclude_none=True)
            data["workspace_id"] = workspace_id
            entity = await self.embeddings.create(data)
            return to_read_model(MerchantEmbeddingRead, entity)

        return await self._write(operation)
