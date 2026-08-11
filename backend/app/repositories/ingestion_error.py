from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ingestion_error import IngestionError
from app.repositories.base import BaseRepository


class IngestionErrorRepository(BaseRepository[IngestionError]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, IngestionError)
