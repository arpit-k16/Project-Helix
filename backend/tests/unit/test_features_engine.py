from __future__ import annotations

import asyncio
from datetime import timedelta

from app.genome_engine.data_provider import MockDataProvider
from app.genome_engine.registry import registry
from app.services.feature_engine import FeatureEngine
from tests.fixtures.features import healthy_business, concentrated_customer_base, zero_transactions, _base_time


class FakeEvidenceRepo:
    def __init__(self) -> None:
        self.rows = []

    async def create(self, data):
        self.rows.append(data)
        return data

    async def list_for_workspace(self, workspace_id):
        return self.rows


def run(coro):
    return asyncio.run(coro)


def test_registry_has_all_feature_definitions():
    names = [fd.name for fd in registry.list_all()]
    expected = {
        "revenue_total",
        "revenue_growth_rate",
        "monthly_revenue",
        "monthly_revenue_growth",
        "order_count",
        "order_growth_rate",
        "average_order_value",
        "aov_growth_rate",
        "new_customer_rate",
        "repeat_purchase_rate",
        "revenue_concentration",
        "top_product_revenue_share",
        "category_revenue_growth",
        "gross_revenue",
        "net_revenue",
        "refund_amount",
        "refund_rate",
        "discount_amount",
        "discount_rate",
        "transaction_success_rate",
        "payment_failure_rate",
        "revenue_volatility",
        "monthly_revenue_variance",
        "monthly_revenue_std",
        "customer_count",
        "new_customer_count",
        "active_customer_count",
        "repeat_customer_count",
        "average_orders_per_customer",
        "average_customer_value",
        "customer_revenue_concentration",
        "customer_retention_proxy",
        "customer_churn_proxy",
        "average_review_rating",
        "negative_review_rate",
        "customer_order_frequency",
        "order_fulfillment_rate",
        "on_time_delivery_rate",
        "average_shipping_days",
        "shipping_delay_rate",
        "order_cancellation_rate",
        "delivery_time_variance",
        "operational_volume",
        "peak_order_volume",
        "order_volume_volatility",
        "customer_concentration",
        "product_concentration",
        "category_concentration",
        "cancellation_rate",
        "delivery_delay_rate",
        "revenue_decline_rate",
        "customer_decline_rate",
        "order_decline_rate",
        "dependency_on_top_customer",
        "dependency_on_top_product",
        "dependency_on_top_category",
        "product_diversification",
        "category_diversification",
        "customer_diversification",
        "revenue_diversification",
        "new_product_rate",
        "new_category_rate",
        "revenue_mix_change",
        "product_mix_change",
        "customer_mix_change",
        "growth_acceleration",
        "growth_deceleration",
    }
    assert expected.issubset(set(names))


def test_healthy_business_growth_and_cash_flow():
    transactions, orders, refunds, customers, reviews = healthy_business()
    provider = MockDataProvider(transactions=transactions, refunds=refunds, orders=orders, customers=customers, reviews=reviews)
    engine = FeatureEngine(provider, FakeEvidenceRepo())
    revenue_total = run(engine.calculate("revenue_total", 1, "30D"))
    aov = run(engine.calculate("average_order_value", 1, "30D"))
    refund_rate = run(engine.calculate("refund_rate", 1, "30D"))
    assert revenue_total.status == "AVAILABLE"
    assert revenue_total.value is not None and revenue_total.value > 0
    assert aov.status == "AVAILABLE" and aov.value is not None
    assert refund_rate.status == "AVAILABLE" and refund_rate.value is not None
    assert 0 <= revenue_total.confidence <= 1


def test_concentration_and_diversification():
    transactions, orders, refunds, customers, reviews = concentrated_customer_base()
    provider = MockDataProvider(transactions=transactions, refunds=refunds, orders=orders, customers=customers, reviews=reviews)
    engine = FeatureEngine(provider, FakeEvidenceRepo())
    concentration = run(engine.calculate("customer_concentration", 1, "30D"))
    diversification = run(engine.calculate("customer_diversification", 1, "30D"))
    assert concentration.status == "AVAILABLE"
    assert diversification.status == "AVAILABLE"
    assert concentration.value is not None and concentration.value > 0.5


def test_product_concentration_unavailable_without_linkage():
    transactions, orders, refunds, customers, reviews = healthy_business()
    provider = MockDataProvider(transactions=transactions, refunds=refunds, orders=orders, customers=customers, reviews=reviews)
    engine = FeatureEngine(provider, FakeEvidenceRepo())
    result = run(engine.calculate("product_concentration", 1, "30D"))
    assert result.status == "UNAVAILABLE"


def test_missing_and_zero_data_behaviour():
    transactions, orders, refunds, customers, reviews = zero_transactions()
    provider = MockDataProvider(transactions=transactions, refunds=refunds, orders=orders, customers=customers, reviews=reviews)
    engine = FeatureEngine(provider, FakeEvidenceRepo())
    revenue_total = run(engine.calculate("revenue_total", 1, "30D"))
    growth = run(engine.calculate("revenue_growth_rate", 1, "30D"))
    assert revenue_total.status == "UNAVAILABLE"
    assert growth.status in {"UNAVAILABLE", "INSUFFICIENT_DATA"}


def test_summary_uses_persisted_evidence():
    transactions, orders, refunds, customers, reviews = healthy_business()
    repo = FakeEvidenceRepo()
    provider = MockDataProvider(transactions=transactions, refunds=refunds, orders=orders, customers=customers, reviews=reviews)
    engine = FeatureEngine(provider, repo)
    run(engine.calculate("revenue_total", 1, "30D"))
    run(engine.calculate("order_count", 1, "30D"))
    summary = run(engine.summarize(1))
    assert "growth" in summary
    assert summary["overall_confidence"] >= 0


def test_insufficient_history_and_window_validation():
    now = _base_time()
    transactions = [{"amount": 100.0, "date": now - timedelta(days=2), "status": "paid"}]
    orders = [{"id": 1, "date": now - timedelta(days=2), "customer_code": "C1", "total_amount": 100.0, "status": "delivered", "shipping_days": 1}]
    provider = MockDataProvider(transactions=transactions, orders=orders)
    engine = FeatureEngine(provider, FakeEvidenceRepo())
    growth = run(engine.calculate("order_growth_rate", 1, "30D"))
    assert growth.status in {"INSUFFICIENT_DATA", "UNAVAILABLE"}
    assert registry.get("revenue_total").version == "1.0"
    try:
        run(engine.calculate("revenue_total", 1, "14D"))
        assert False, "Expected unsupported window"
    except ValueError:
        assert True
