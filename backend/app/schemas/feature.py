from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import APIModel


class FeatureCalculateRequest(APIModel):
    feature_name: str | None = Field(default=None, max_length=160)
    time_window: str = Field(default="30D", pattern=r"^(7D|30D|90D|180D|365D)$")
    background: bool = False


class FeatureEvidenceResponse(APIModel):
    id: UUID
    workspace_id: UUID
    feature_name: str
    feature_version: str
    domain: str
    value: float | None
    status: str
    confidence: float
    sample_size: int
    data_completeness: float
    historical_coverage: float
    time_window: str
    source_entities: list[str]
    required_fields: list[str]
    formula: str
    limitations: str
    calculated_at: datetime
    created_at: datetime
    data_quality_json: dict | None = None


class FeatureJobResponse(APIModel):
    id: UUID
    workspace_id: UUID
    status: str
    feature_name: str | None = None
    feature_version: str | None = None
    time_window: str
    progress: int
    features_processed: int
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error: str | None = None
    created_at: datetime
    updated_at: datetime
