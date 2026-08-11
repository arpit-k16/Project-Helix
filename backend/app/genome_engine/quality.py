from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class DataQualityMetrics:
    missingness: float
    duplicate_rate: float
    invalid_rate: float
    sample_size: int
    historical_coverage: float
    currency_consistency: float


def safe_rate(numerator: float, denominator: float) -> float:
    if denominator <= 0:
        return 0.0
    return round(numerator / denominator, 4)


def build_data_quality(
    *,
    missing_required: int,
    total_observed: int,
    sample_size: int,
    historical_coverage: float,
    duplicate_rate: float = 0.0,
    invalid_rate: float = 0.0,
    currency_consistency: float = 1.0,
) -> DataQualityMetrics:
    return DataQualityMetrics(
        missingness=safe_rate(float(missing_required), float(total_observed)),
        duplicate_rate=duplicate_rate,
        invalid_rate=invalid_rate,
        sample_size=sample_size,
        historical_coverage=historical_coverage,
        currency_consistency=currency_consistency,
    )
