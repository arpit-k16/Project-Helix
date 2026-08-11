from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict


class FeatureStatus:
    AVAILABLE = "AVAILABLE"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    UNAVAILABLE = "UNAVAILABLE"
    INVALID = "INVALID"


@dataclass
class FeatureEvidence:
    feature: str
    value: float | None
    window: str
    confidence: float
    sample_size: int
    data_completeness: float
    historical_coverage: float | None = None
    source_entities: List[str] = field(default_factory=list)
    formula: str | None = None
    version: str | None = None
    status: str = FeatureStatus.UNAVAILABLE
    calculated_at: datetime | None = None
    required_fields: List[str] = field(default_factory=list)
    feature_type: str | None = None
    limitations: str | None = None
    data_quality: Dict | None = None

    def to_dict(self) -> Dict:
        return {
            "feature": self.feature,
            "value": self.value,
            "window": self.window,
            "confidence": self.confidence,
            "sample_size": self.sample_size,
            "data_completeness": self.data_completeness,
            "historical_coverage": self.historical_coverage,
            "source_entities": self.source_entities,
            "formula": self.formula,
            "version": self.version,
            "status": self.status,
            "calculated_at": self.calculated_at.isoformat() if self.calculated_at else None,
            "required_fields": self.required_fields,
            "feature_type": self.feature_type,
            "limitations": self.limitations,
            "data_quality": self.data_quality,
        }
