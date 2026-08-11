from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from statistics import mean, pstdev, pvariance

from app.genome_engine.data_provider import DataProvider
from app.genome_engine.quality import build_data_quality
from app.genome_engine.evidence import FeatureEvidence, FeatureStatus
from app.genome_engine.registry import FeatureDefinition, registry
from app.genome_engine.types import DistributionPoint, WindowMetrics
from app.models.feature_evidence import FeatureEvidenceStatus
from app.repositories.feature_evidence import FeatureEvidenceRepository


WINDOW_MAP = {
    "7D": 7,
    "30D": 30,
    "90D": 90,
    "180D": 180,
    "365D": 365,
}


def safe_div(numerator: float | int | None, denominator: float | int | None) -> float | None:
    if numerator is None or denominator is None:
        return None
    if denominator == 0:
        return None
    return float(numerator) / float(denominator)


def clamp(value: float, lower: float = 0.0, upper: float = 1.0) -> float:
    return max(lower, min(upper, value))


def series_mean(values: list[float]) -> float | None:
    if not values:
        return None
    return float(mean(values))


def series_variance(values: list[float]) -> float | None:
    if len(values) < 2:
        return None
    return float(pvariance(values))


def series_std(values: list[float]) -> float | None:
    if len(values) < 2:
        return None
    return float(pstdev(values))


class FeatureEngine:
    def __init__(self, data_provider: DataProvider, evidence_repo: FeatureEvidenceRepository | None = None) -> None:
        self.data_provider = data_provider
        self.evidence_repo = evidence_repo

    @staticmethod
    def _window_dates(window: str) -> tuple[datetime, datetime]:
        days = WINDOW_MAP.get(window)
        if not days:
            raise ValueError("Unsupported window")
        end = datetime.now(timezone.utc)
        start = end - timedelta(days=days)
        return start, end

    @staticmethod
    def _confidence(data_completeness: float, sample_size: int, historical_coverage: float, source_factor: float = 1.0) -> float:
        sample_factor = 0.0 if sample_size <= 0 else min(1.0, math.log10(sample_size + 1) / 3.0)
        confidence = data_completeness * sample_factor * clamp(historical_coverage) * clamp(source_factor)
        return round(clamp(confidence), 4)

    @staticmethod
    def _status_from_value(value: float | None, sample_size: int, history_ok: bool, source_ok: bool, invalid: bool = False) -> str:
        if invalid:
            return FeatureStatus.INVALID
        if not source_ok:
            return FeatureStatus.UNAVAILABLE
        if sample_size <= 0:
            return FeatureStatus.UNAVAILABLE
        if not history_ok:
            return FeatureStatus.INSUFFICIENT_DATA
        if value is None:
            return FeatureStatus.UNAVAILABLE
        return FeatureStatus.AVAILABLE

    @staticmethod
    def _quality(metrics: WindowMetrics) -> dict[str, float]:
        quality = build_data_quality(
            missing_required=metrics.missing_required,
            total_observed=max(1, metrics.total_source_rows),
            sample_size=metrics.sample_size,
            historical_coverage=metrics.historical_coverage,
            duplicate_rate=0.0,
            invalid_rate=0.0,
            currency_consistency=1.0 if not metrics.currency_codes or len(set(metrics.currency_codes)) == 1 else 0.0,
        )
        return {
            "missingness": quality.missingness,
            "duplicate_rate": quality.duplicate_rate,
            "invalid_rate": quality.invalid_rate,
            "sample_size": quality.sample_size,
            "historical_coverage": quality.historical_coverage,
            "currency_consistency": quality.currency_consistency,
        }

    @staticmethod
    def _distribution_shares(points: list[DistributionPoint]) -> list[float]:
        total = sum(p.revenue for p in points)
        if total <= 0:
            return []
        return [p.revenue / total for p in points if p.revenue > 0]

    @staticmethod
    def _top_share(points: list[DistributionPoint]) -> float | None:
        total = sum(p.revenue for p in points)
        if total <= 0 or not points:
            return None
        return max(p.revenue for p in points) / total

    @staticmethod
    def _hhi(points: list[DistributionPoint]) -> float | None:
        shares = FeatureEngine._distribution_shares(points)
        if not shares:
            return None
        return sum(share * share for share in shares)

    @staticmethod
    def _mix_change(current: list[DistributionPoint], previous: list[DistributionPoint]) -> float | None:
        current_total = sum(p.revenue for p in current)
        previous_total = sum(p.revenue for p in previous)
        if current_total <= 0 or previous_total <= 0:
            return None
        current_map = {p.key: p.revenue / current_total for p in current}
        previous_map = {p.key: p.revenue / previous_total for p in previous}
        keys = set(current_map) | set(previous_map)
        return 0.5 * sum(abs(current_map.get(key, 0.0) - previous_map.get(key, 0.0)) for key in keys)

    async def calculate(self, feature_name: str, workspace_id, window: str) -> FeatureEvidence:
        definition = registry.get(feature_name)
        if definition is None:
            return FeatureEvidence(
                feature=feature_name,
                value=None,
                window=window,
                confidence=0.0,
                sample_size=0,
                data_completeness=0.0,
                source_entities=[],
                formula="unknown",
                version="unknown",
                status=FeatureStatus.INVALID,
                calculated_at=datetime.now(timezone.utc),
            )

        if window not in definition.supported_windows:
            raise ValueError(f"Window {window} not supported for {feature_name}")

        start, end = self._window_dates(window)
        prev_start, prev_end = self._previous_window(start, end)
        current = await self.data_provider.window_metrics(workspace_id, start, end)
        previous = await self.data_provider.previous_window_metrics(workspace_id, start, end)
        prior = None
        if definition.name in {"growth_acceleration", "growth_deceleration"}:
            prior = await self.data_provider.previous_window_metrics(workspace_id, prev_start, prev_end)
        return await self._calculate_feature(definition, workspace_id, window, current, previous, prior, start, end, prev_start, prev_end)

    @staticmethod
    def _previous_window(start: datetime, end: datetime) -> tuple[datetime, datetime]:
        width = end - start
        return start - width, start

    async def _calculate_feature(
        self,
        definition: FeatureDefinition,
        workspace_id,
        window: str,
        current: WindowMetrics,
        previous: WindowMetrics,
        prior: WindowMetrics | None,
        start: datetime,
        end: datetime,
        prev_start: datetime,
        prev_end: datetime,
    ) -> FeatureEvidence:
        result = self._compute_feature_value(definition, current, previous, prior)
        quality = self._quality(current)
        source_ok = result["status"] != FeatureStatus.UNAVAILABLE
        confidence = self._confidence(current.data_completeness, current.sample_size, current.historical_coverage, 1.0 if source_ok else 0.0)
        if result["status"] == FeatureStatus.AVAILABLE:
            confidence = self._confidence(current.data_completeness, current.sample_size, current.historical_coverage, 1.0)
        evidence = FeatureEvidence(
            feature=definition.name,
            value=result["value"],
            window=window,
            confidence=confidence,
            sample_size=current.sample_size,
            data_completeness=current.data_completeness,
            historical_coverage=current.historical_coverage,
            source_entities=result["source_entities"],
            formula=definition.formula,
            version=definition.version,
            status=result["status"],
            calculated_at=datetime.now(timezone.utc),
            required_fields=definition.required_fields,
            feature_type=definition.feature_type,
            limitations=definition.limitations,
            data_quality=quality,
        )
        if self.evidence_repo is not None:
            await self.evidence_repo.create(
                {
                    "workspace_id": workspace_id,
                    "feature_name": definition.name,
                    "feature_version": definition.version,
                    "domain": definition.domain,
                    "value": result["value"],
                    "status": self._model_status(result["status"]),
                    "confidence": confidence,
                    "sample_size": current.sample_size,
                    "data_completeness": current.data_completeness,
                    "historical_coverage": current.historical_coverage,
                    "time_window": window,
                    "source_entities": result["source_entities"],
                    "required_fields": definition.required_fields,
                    "formula": definition.formula,
                    "limitations": definition.limitations,
                    "calculated_at": evidence.calculated_at,
                    "data_quality_json": quality,
                }
            )
        return evidence

    @staticmethod
    def _model_status(status: str) -> FeatureEvidenceStatus:
        try:
            return FeatureEvidenceStatus[status]
        except KeyError:
            return FeatureEvidenceStatus.UNAVAILABLE

    def _compute_feature_value(self, definition: FeatureDefinition, current: WindowMetrics, previous: WindowMetrics, prior: WindowMetrics | None) -> dict[str, object]:
        name = definition.name
        if name == "revenue_total":
            value = current.gross_revenue
            return self._available(value, ["transactions"])
        if name == "gross_revenue":
            value = current.gross_revenue
            return self._available(value, ["transactions"])
        if name == "net_revenue":
            value = current.net_revenue
            return self._available(value, ["transactions", "refunds"])
        if name in {"refund_amount"}:
            return self._available(current.refund_amount, ["refunds"])
        if name in {"order_count", "operational_volume"}:
            return self._available(current.order_count, ["orders"])
        if name == "transaction_success_rate":
            value = safe_div(current.transaction_success_count, current.transaction_count)
            return self._ratio(value, current.transaction_count, ["transactions"])
        if name == "payment_failure_rate":
            value = safe_div(current.transaction_failure_count, current.transaction_count)
            return self._ratio(value, current.transaction_count, ["transactions"])
        if name == "refund_rate":
            value = safe_div(current.refund_amount, current.gross_revenue)
            return self._ratio(value, current.sample_size, ["transactions", "refunds"])
        if name == "discount_amount" or name == "discount_rate":
            return self._unavailable(["orders"])
        if name == "average_order_value":
            value = safe_div(current.gross_revenue, current.order_count)
            return self._ratio(value, current.order_count, ["orders", "transactions"])
        if name == "revenue_growth_rate":
            return self._growth(current.gross_revenue, previous.gross_revenue, ["transactions"], previous.sample_size > 0)
        if name == "monthly_revenue":
            months = max(1, len(current.monthly_revenues))
            value = safe_div(sum(current.monthly_revenues), months)
            return self._ratio(value, current.sample_size, ["transactions"])
        if name == "monthly_revenue_growth":
            current_value = safe_div(sum(current.monthly_revenues), max(1, len(current.monthly_revenues)))
            previous_value = safe_div(sum(previous.monthly_revenues), max(1, len(previous.monthly_revenues)))
            return self._growth(current_value, previous_value, ["transactions"], previous.sample_size > 0)
        if name == "order_growth_rate":
            return self._growth(current.order_count, previous.order_count, ["orders"], previous.sample_size > 0)
        if name == "aov_growth_rate":
            current_aov = safe_div(current.gross_revenue, current.order_count)
            previous_aov = safe_div(previous.gross_revenue, previous.order_count)
            return self._growth(current_aov, previous_aov, ["orders", "transactions"], previous.sample_size > 0)
        if name == "new_customer_rate":
            return self._ratio(safe_div(current.new_customer_count, current.customer_count), current.customer_count, ["customers", "orders"])
        if name == "repeat_purchase_rate":
            return self._ratio(safe_div(current.repeat_customer_count, current.customer_count), current.customer_count, ["orders", "customers"])
        if name in {"customer_count", "active_customer_count"}:
            return self._available(current.customer_count if name == "customer_count" else current.active_customer_count, ["orders"])
        if name == "new_customer_count":
            return self._available(current.new_customer_count, ["customers"])
        if name == "repeat_customer_count":
            return self._available(current.repeat_customer_count, ["orders"])
        if name == "average_orders_per_customer":
            return self._ratio(safe_div(current.order_count, current.customer_count), current.customer_count, ["orders"])
        if name == "average_customer_value":
            return self._ratio(safe_div(current.gross_revenue, current.customer_count), current.customer_count, ["orders", "transactions"])
        if name in {"customer_count", "customer_revenue_concentration", "customer_concentration", "dependency_on_top_customer", "revenue_concentration"}:
            share = self._top_share(current.customer_revenue)
            if share is None:
                return self._unavailable(["orders"])
            return self._ratio(share, current.customer_count, ["orders"])
        if name in {"customer_retention_proxy", "customer_churn_proxy"}:
            retention = safe_div(current.repeat_customer_count, current.customer_count)
            if retention is None:
                return self._unavailable(["orders"])
            value = retention if name == "customer_retention_proxy" else 1.0 - retention
            return self._ratio(value, current.customer_count, ["orders"])
        if name == "average_review_rating":
            if current.average_review_rating is None:
                return self._unavailable(["reviews"])
            return self._available(current.average_review_rating, ["reviews"])
        if name == "negative_review_rate":
            value = safe_div(current.negative_review_count, current.review_count)
            return self._ratio(value, current.review_count, ["reviews"])
        if name == "customer_order_frequency":
            value = safe_div(current.order_count, current.customer_count)
            return self._ratio(value, current.customer_count, ["orders"])
        if name == "order_fulfillment_rate":
            value = safe_div(current.fulfilled_order_count, current.order_count)
            return self._ratio(value, current.order_count, ["orders"])
        if name == "on_time_delivery_rate":
            value = safe_div(current.on_time_delivery_count, current.fulfilled_order_count)
            return self._ratio(value, current.fulfilled_order_count, ["orders"])
        if name == "average_shipping_days":
            value = safe_div(current.shipping_days_sum, current.shipping_observation_count)
            return self._ratio(value, current.shipping_observation_count, ["orders"])
        if name == "shipping_delay_rate":
            value = safe_div(current.delayed_delivery_count, current.shipping_observation_count)
            return self._ratio(value, current.shipping_observation_count, ["orders"])
        if name == "order_cancellation_rate" or name == "cancellation_rate":
            value = safe_div(current.cancellation_count, current.order_count)
            return self._ratio(value, current.order_count, ["orders"])
        if name == "delivery_time_variance":
            if current.shipping_observation_count < 2:
                return self._insufficient(["orders"])
            mean_value = safe_div(current.shipping_days_sum, current.shipping_observation_count)
            if mean_value is None:
                return self._insufficient(["orders"])
            variance = (current.shipping_days_sumsq / current.shipping_observation_count) - (mean_value * mean_value)
            return self._available(max(0.0, variance), ["orders"])
        if name == "peak_order_volume":
            if not current.daily_order_counts:
                return self._unavailable(["orders"])
            return self._available(max(current.daily_order_counts), ["orders"])
        if name == "order_volume_volatility":
            if len(current.daily_order_counts) < 2:
                return self._insufficient(["orders"])
            value = series_std([float(v) for v in current.daily_order_counts])
            return self._available(value, ["orders"])
        if name == "revenue_volatility":
            if len(current.monthly_revenues) < 2:
                return self._insufficient(["transactions"])
            mu = series_mean(current.monthly_revenues)
            sigma = series_std(current.monthly_revenues)
            if mu is None or sigma is None or mu == 0:
                return self._unavailable(["transactions"])
            return self._available(sigma / mu, ["transactions"])
        if name == "monthly_revenue_variance":
            if len(current.monthly_revenues) < 2:
                return self._insufficient(["transactions"])
            var = series_variance(current.monthly_revenues)
            return self._available(var, ["transactions"])
        if name == "monthly_revenue_std":
            if len(current.monthly_revenues) < 2:
                return self._insufficient(["transactions"])
            std = series_std(current.monthly_revenues)
            return self._available(std, ["transactions"])
        if name in {"revenue_decline_rate", "customer_decline_rate", "order_decline_rate"}:
            current_value = {
                "revenue_decline_rate": current.gross_revenue,
                "customer_decline_rate": current.customer_count,
                "order_decline_rate": current.order_count,
            }[name]
            previous_value = {
                "revenue_decline_rate": previous.gross_revenue,
                "customer_decline_rate": previous.customer_count,
                "order_decline_rate": previous.order_count,
            }[name]
            if previous_value <= 0:
                return self._insufficient([definition.required_fields[0].split(".")[0]])
            decline = max(0.0, (previous_value - current_value) / previous_value)
            return self._available(decline, [definition.required_fields[0].split(".")[0]])
        if name in {"product_concentration", "top_product_revenue_share", "dependency_on_top_product", "product_diversification", "product_mix_change"}:
            return self._unavailable(["products"])
        if name in {"category_concentration", "category_revenue_growth", "dependency_on_top_category", "category_diversification", "new_category_rate", "revenue_mix_change"}:
            if name == "new_category_rate":
                return self._unavailable(["products"])
            if name == "category_revenue_growth":
                return self._unavailable(["products"])
            return self._unavailable(["products"])
        if name in {"new_product_rate"}:
            return self._unavailable(["products"])
        if name == "revenue_diversification":
            hhi = self._hhi(current.customer_revenue)
            if hhi is None:
                return self._unavailable(["orders"])
            return self._available(1.0 - hhi, ["orders"])
        if name in {"customer_diversification"}:
            share = self._top_share(current.customer_revenue)
            if share is None:
                return self._unavailable(["orders"])
            return self._available(1.0 - share, ["orders"])
        if name in {"growth_acceleration", "growth_deceleration"}:
            current_growth = safe_div(current.gross_revenue - previous.gross_revenue, previous.gross_revenue)
            previous_growth = None
            if prior is not None and prior.gross_revenue > 0:
                previous_growth = safe_div(previous.gross_revenue - prior.gross_revenue, prior.gross_revenue)
            if current_growth is None or previous_growth is None:
                return self._insufficient(["transactions"])
            accel = current_growth - previous_growth
            value = accel if name == "growth_acceleration" else -accel
            return self._available(value, ["transactions"])
        if name in {"revenue_total", "gross_revenue", "net_revenue", "refund_amount", "transaction_success_rate", "payment_failure_rate", "customer_count", "new_customer_count", "active_customer_count", "repeat_customer_count", "repeat_purchase_rate", "average_orders_per_customer", "average_customer_value", "customer_revenue_concentration", "customer_retention_proxy", "customer_churn_proxy", "average_review_rating", "negative_review_rate", "customer_order_frequency", "order_fulfillment_rate", "on_time_delivery_rate", "average_shipping_days", "shipping_delay_rate", "order_cancellation_rate", "refund_rate"}:
            return self._unavailable(definition.required_fields)
        if name in {"revenue_concentration"}:
            return self._available(self._top_share(current.customer_revenue), ["orders"])
        return self._unavailable(definition.required_fields)

    def _available(self, value: float | None, source_entities: list[str]) -> dict[str, object]:
        return {"value": value, "status": FeatureStatus.AVAILABLE if value is not None else FeatureStatus.UNAVAILABLE, "source_entities": source_entities}

    def _unavailable(self, source_entities: list[str]) -> dict[str, object]:
        return {"value": None, "status": FeatureStatus.UNAVAILABLE, "source_entities": source_entities}

    def _insufficient(self, source_entities: list[str]) -> dict[str, object]:
        return {"value": None, "status": FeatureStatus.INSUFFICIENT_DATA, "source_entities": source_entities}

    def _ratio(self, value: float | None, sample_size: int, source_entities: list[str]) -> dict[str, object]:
        if value is None:
            return self._insufficient(source_entities) if sample_size > 0 else self._unavailable(source_entities)
        return {"value": value, "status": FeatureStatus.AVAILABLE, "source_entities": source_entities}

    def _growth(self, current_value: float | None, previous_value: float | None, source_entities: list[str], has_history: bool) -> dict[str, object]:
        if current_value is None:
            return self._unavailable(source_entities)
        if previous_value is None or previous_value == 0:
            return self._insufficient(source_entities) if has_history else self._unavailable(source_entities)
        return {"value": (current_value - previous_value) / previous_value, "status": FeatureStatus.AVAILABLE, "source_entities": source_entities}

    async def summarize(self, workspace_id) -> dict[str, object]:
        if self.evidence_repo is None:
            return {}
        rows = await self.evidence_repo.list_for_workspace(workspace_id)
        latest: dict[tuple[str, str], object] = {}
        for row in rows:
            key = (str(row.feature_name), str(row.time_window))
            if key not in latest:
                latest[key] = row
        summary: dict[str, dict[str, int]] = {}
        for domain in {"growth", "cash_flow", "customer", "operations", "risk", "adaptability"}:
            summary[domain] = {"available": 0, "insufficient_data": 0, "unavailable": 0, "invalid": 0}
        total_confidence = 0.0
        total_completeness = 0.0
        total_coverage = 0.0
        count = 0
        for row in latest.values():
            domain = str(row.domain).lower()
            bucket = summary.setdefault(domain, {"available": 0, "insufficient_data": 0, "unavailable": 0, "invalid": 0})
            status = getattr(row.status, "value", str(row.status)).lower()
            if status in bucket:
                bucket[status] += 1
            count += 1
            total_confidence += float(row.confidence or 0)
            total_completeness += float(row.data_completeness or 0)
            total_coverage += float(row.historical_coverage or 0)
        return {
            **summary,
            "overall_confidence": round(total_confidence / count, 4) if count else 0.0,
            "overall_data_completeness": round(total_completeness / count, 4) if count else 0.0,
            "historical_coverage": round(total_coverage / count, 4) if count else 0.0,
        }
