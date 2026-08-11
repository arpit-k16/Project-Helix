from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

from app.genome_engine.types import DistributionPoint, WindowMetrics


class DataProvider:
    async def window_metrics(self, workspace_id, start: datetime, end: datetime) -> WindowMetrics:
        raise NotImplementedError

    async def previous_window_metrics(self, workspace_id, start: datetime, end: datetime) -> WindowMetrics:
        raise NotImplementedError


class MockDataProvider(DataProvider):
    def __init__(
        self,
        transactions: List[Dict[str, Any]] | None = None,
        refunds: List[Dict[str, Any]] | None = None,
        orders: List[Dict[str, Any]] | None = None,
        customers: List[Dict[str, Any]] | None = None,
        products: List[Dict[str, Any]] | None = None,
        reviews: List[Dict[str, Any]] | None = None,
    ) -> None:
        self.transactions = transactions or []
        self.refunds = refunds or []
        self.orders = orders or []
        self.customers = customers or []
        self.products = products or []
        self.reviews = reviews or []

    @staticmethod
    def _in_window(ts: datetime | None, start: datetime, end: datetime) -> bool:
        return ts is not None and start <= ts <= end

    async def window_metrics(self, workspace_id, start: datetime, end: datetime) -> WindowMetrics:
        orders = [o for o in self.orders if self._in_window(o.get("date"), start, end)]
        transactions = [t for t in self.transactions if self._in_window(t.get("date"), start, end)]
        refunds = [r for r in self.refunds if self._in_window(r.get("date"), start, end)]
        reviews = [r for r in self.reviews if self._in_window(r.get("date"), start, end)]
        customers = [c for c in self.customers if self._in_window(c.get("date") or c.get("signup_date"), start, end)]

        order_count = len(orders)
        revenue = sum(float(t.get("amount", 0) or 0) for t in transactions if t.get("status") != "failed")
        refund_amount = sum(float(r.get("amount", 0) or 0) for r in refunds)
        success_count = sum(1 for t in transactions if t.get("status") != "failed")
        failure_count = sum(1 for t in transactions if t.get("status") == "failed")
        customer_codes = [o.get("customer_code") for o in orders if o.get("customer_code") is not None]
        distinct_customers = sorted(set(customer_codes))
        customer_order_counts: dict[str, int] = {}
        customer_revenue: dict[str, float] = {}
        product_revenue: dict[str, float] = {}
        category_revenue: dict[str, float] = {}
        for o in orders:
            cust = o.get("customer_code")
            if cust is not None:
                customer_order_counts[cust] = customer_order_counts.get(cust, 0) + 1
                customer_revenue[cust] = customer_revenue.get(cust, 0.0) + float(o.get("total_amount", 0) or 0)
            sku = o.get("product_code")
            if sku is not None:
                product_revenue[sku] = product_revenue.get(sku, 0.0) + float(o.get("total_amount", 0) or 0)
            cat = o.get("category")
            if cat is not None:
                category_revenue[cat] = category_revenue.get(cat, 0.0) + float(o.get("total_amount", 0) or 0)
        repeat_customers = sum(1 for _, cnt in customer_order_counts.items() if cnt > 1)
        new_customers = sum(1 for c in self.customers if self._in_window(c.get("signup_date"), start, end))
        fulfilled = sum(1 for o in orders if o.get("status") in {"shipped", "delivered"})
        on_time = sum(1 for o in orders if o.get("status") == "delivered" and int(o.get("shipping_days") or 0) <= 0)
        canceled = sum(1 for o in orders if o.get("status") == "cancelled")
        delayed = sum(1 for o in orders if o.get("shipping_days") is not None and int(o.get("shipping_days") or 0) > 0)
        shipping_days = [float(o.get("shipping_days")) for o in orders if o.get("shipping_days") is not None]
        avg_rating = sum(float(r.get("rating", 0) or 0) for r in reviews) / len(reviews) if reviews else None
        negative_reviews = sum(1 for r in reviews if int(r.get("rating") or 0) <= 2)
        daily_counts: dict[str, int] = {}
        for o in orders:
            key = o.get("date").date().isoformat() if o.get("date") else None
            if key:
                daily_counts[key] = daily_counts.get(key, 0) + 1
        monthly_revenue = {}
        for t in transactions:
            if t.get("date"):
                key = t["date"].strftime("%Y-%m")
                monthly_revenue[key] = monthly_revenue.get(key, 0.0) + float(t.get("amount", 0) or 0)
        return WindowMetrics(
            window_start=start,
            window_end=end,
            order_count=order_count,
            gross_revenue=revenue,
            net_revenue=revenue - refund_amount,
            refund_amount=refund_amount,
            transaction_count=len(transactions),
            transaction_success_count=success_count,
            transaction_failure_count=failure_count,
            customer_count=len(distinct_customers),
            new_customer_count=new_customers,
            active_customer_count=len(distinct_customers),
            repeat_customer_count=repeat_customers,
            average_review_rating=avg_rating,
            negative_review_count=negative_reviews,
            review_count=len(reviews),
            fulfilled_order_count=fulfilled,
            on_time_delivery_count=on_time,
            shipping_observation_count=len(shipping_days),
            shipping_days_sum=sum(shipping_days),
            shipping_days_sumsq=sum(v * v for v in shipping_days),
            cancellation_count=canceled,
            delayed_delivery_count=delayed,
            daily_order_counts=list(daily_counts.values()),
            monthly_revenues=list(monthly_revenue.values()),
            customer_revenue=[DistributionPoint(k, v, customer_order_counts[k]) for k, v in customer_revenue.items()],
            product_revenue=[DistributionPoint(k, v, 1) for k, v in product_revenue.items()],
            category_revenue=[DistributionPoint(k, v, 1) for k, v in category_revenue.items()],
            distinct_products=len(product_revenue),
            distinct_categories=len(category_revenue),
            currency_codes=[],
            missing_required=0,
            total_source_rows=len(orders) + len(transactions) + len(refunds) + len(reviews),
        )

    async def previous_window_metrics(self, workspace_id, start: datetime, end: datetime) -> WindowMetrics:
        width = end - start
        previous_start = start - width
        previous_end = start
        return await self.window_metrics(workspace_id, previous_start, previous_end)
