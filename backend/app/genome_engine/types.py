from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(slots=True)
class DistributionPoint:
    key: str
    revenue: float
    count: int


@dataclass(slots=True)
class WindowMetrics:
    window_start: datetime
    window_end: datetime
    order_count: int = 0
    gross_revenue: float = 0.0
    net_revenue: float = 0.0
    refund_amount: float = 0.0
    discount_amount: float | None = None
    discount_count: int | None = None
    transaction_count: int = 0
    transaction_success_count: int = 0
    transaction_failure_count: int = 0
    customer_count: int = 0
    new_customer_count: int = 0
    active_customer_count: int = 0
    repeat_customer_count: int = 0
    average_review_rating: float | None = None
    negative_review_count: int = 0
    review_count: int = 0
    fulfilled_order_count: int = 0
    on_time_delivery_count: int = 0
    shipping_observation_count: int = 0
    shipping_days_sum: float = 0.0
    shipping_days_sumsq: float = 0.0
    cancellation_count: int = 0
    delayed_delivery_count: int = 0
    daily_order_counts: list[int] = field(default_factory=list)
    monthly_revenues: list[float] = field(default_factory=list)
    customer_revenue: list[DistributionPoint] = field(default_factory=list)
    product_revenue: list[DistributionPoint] = field(default_factory=list)
    category_revenue: list[DistributionPoint] = field(default_factory=list)
    distinct_products: int = 0
    distinct_categories: int = 0
    currency_codes: list[str] = field(default_factory=list)
    missing_required: int = 0
    total_source_rows: int = 0

    @property
    def sample_size(self) -> int:
        return max(self.order_count, self.transaction_count, self.review_count, self.customer_count)

    @property
    def data_completeness(self) -> float:
        if self.total_source_rows <= 0:
            return 0.0
        observed = max(0, self.total_source_rows - self.missing_required)
        return min(1.0, observed / self.total_source_rows)

    @property
    def historical_coverage(self) -> float:
        days = max(1, (self.window_end - self.window_start).days)
        if not self.daily_order_counts:
            return 0.0
        return min(1.0, len(self.daily_order_counts) / days)


@dataclass(slots=True)
class FeatureComputation:
    value: float | None
    status: str
    sample_size: int
    data_completeness: float
    historical_coverage: float
    source_entities: list[str]
    required_fields: list[str]
    formula: str
    limitations: str
    feature_type: str
    confidence: float
    extra: dict[str, Any] = field(default_factory=dict)
