from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.merchant_genome import MerchantGenome
from app.repositories.base import BaseRepository, Pagination


class MerchantGenomeRepository(BaseRepository[MerchantGenome]):
    default_options = (joinedload(MerchantGenome.merchant),)

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, MerchantGenome)

    async def get_latest_for_merchant(self, merchant_id: UUID) -> MerchantGenome | None:
        statement = (
            self._base_statement(include_deleted=False)
            .where(MerchantGenome.merchant_id == merchant_id)
            .order_by(MerchantGenome.generated_at.desc())
            .limit(1)
        )
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def list_by_merchant(
        self,
        merchant_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[MerchantGenome]:
        return await self.filter(
            {"merchant_id": merchant_id},
            pagination=pagination,
            sort_by="generated_at",
        )

    async def list_versions(self, merchant_id: UUID) -> list[str]:
        statement = (
            select(MerchantGenome.genome_version)
            .where(MerchantGenome.merchant_id == merchant_id, MerchantGenome.deleted_at.is_(None))
            .distinct()
            .order_by(MerchantGenome.genome_version.asc())
        )
        result = await self.session.execute(statement)
        return list(result.scalars().all())
