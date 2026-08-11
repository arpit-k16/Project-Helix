from __future__ import annotations

from datetime import UTC, datetime
from io import TextIOWrapper
from typing import BinaryIO

from app.repositories.data_source import DataSourceRepository
from app.repositories.ingestion_job import IngestionJobRepository
from app.storage.local import LocalStorageBackend
from app.services.base import ApplicationService
from app.domain.exceptions import ValidationException
from app.schemas.dataset import UploadResponse


class IngestionService(ApplicationService):
    def __init__(self, *, storage: LocalStorageBackend, data_sources: DataSourceRepository, jobs: IngestionJobRepository, transaction_manager=None):
        super().__init__(transaction_manager)
        self.storage = storage
        self.data_sources = data_sources
        self.jobs = jobs

    async def upload_csv(self, *, workspace_id, uploaded_file: BinaryIO, filename: str, created_by) -> UploadResponse:
        # save file
        file_id, size, file_hash = self.storage.save(uploaded_file, filename=filename)
        # create datasource record
        ds = await self.data_sources.create(
            {
                "workspace_id": workspace_id,
                "merchant_id": None,
                "name": filename,
                "source_type": "csv",
                "file_name": filename,
                "file_id": file_id,
                "file_size": size,
                "file_hash": file_hash,
                "status": "uploaded",
                "created_by": created_by,
            }
        )
        return UploadResponse(id=ds.id, file_id=file_id, file_hash=file_hash)

