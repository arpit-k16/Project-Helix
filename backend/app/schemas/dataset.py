from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import APIModel


class UploadResponse(APIModel):
    id: UUID
    file_id: str
    file_hash: str


class DataSourceResponse(APIModel):
    id: UUID
    name: str
    source_type: str
    status: str
    row_count: int | None = None
    column_count: int | None = None
    created_at: datetime
    updated_at: datetime


class InspectionResponse(APIModel):
    data_source_id: UUID
    inspection: dict
