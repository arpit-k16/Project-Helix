from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import case, distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.genome_engine.data_provider import DataProvider
from app.genome_engine.types import DistributionPoint, WindowMetrics
from app.models.customer import Customer
from app.models.order import Order, OrderStatus
from app.models.refund import Refund
from app.models.review import Review
from app.models.transaction import PaymentStatus, Transaction


SUCCESS_STATUSES = {PaymentStatus.PAID, PaymentStatus.AUTHORIZED, PaymentStatus.REFUNDED, PaymentStatus.PARTIALLY_REFUNDED}
FULFILLMENT_STATUSES = {OrderStatus.SHIPPED, OrderStatus.DELIVERED}


class SQLDataProvider(DataProvider):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @staticmethod
    def _shift_window(start: datetime, end: datetime) -> tuple[datetime, datetime]:
        width = end - start
        previous_end = start
        previous_start = start - width
        return previous_start, previous_end

    async def previous_window_metrics(self, workspace_id, start: datetime, end: datetime) -> WindowMetrics:
        previous_start, previous_end = self._shift_window(start, end)
        return await self.window_metrics(workspace_id, previous_start, previous_end)

    async def window_metrics(self, workspace_id, start: datetime, end: datetime) -> WindowMetrics:
        order_metrics = await self._order_metrics(workspace_id, start, end)
        tx_metrics = await self._transaction_metrics(workspace_id, start, end)
        refund_metrics = await self._refund_metrics(workspace_id, start, end)
        customer_metrics = await self._customer_metrics(workspace_id, start, end)
        review_metrics = await self._review_metrics(workspace_id, start, end)
        daily_order_counts = await self._daily_order_counts(workspace_id, start, end)
        monthly_revenues = await self._monthly_revenues(workspace_id, start, end)
        customer_revenue = await self._customer_revenue_distribution(workspace_id, start, end)

        missing_required = 0
        total_source_rows = (
            order_metrics["order_count"]
            + tx_metrics["transaction_count"]
            + refund_metrics["refund_count"]
            + review_metrics["review_count"]
        )

        return WindowMetrics(
            window_start=start,
            window_end=end,
            order_count=order_metrics["order_count"],
            gross_revenue=tx_metrics["gross_revenue"],
            net_revenue=max(0.0, tx_metrics["gross_revenue"] - refund_metrics["refund_amount"]),
            refund_amount=refund_metrics["refund_amount"],
            discount_amount=None,
            discount_count=None,
            transaction_count=tx_metrics["transaction_count"],
            transaction_success_count=tx_metrics["transaction_success_count"],
            transaction_failure_count=tx_metrics["transaction_failure_count"],
            customer_count=customer_metrics["customer_count"],
            new_customer_count=customer_metrics["new_customer_count"],
            active_customer_count=customer_metrics["active_customer_count"],
            repeat_customer_count=customer_metrics["repeat_customer_count"],
            average_review_rating=review_metrics["average_review_rating"],
            negative_review_count=review_metrics["negative_review_count"],
            review_count=review_metrics["review_count"],
            fulfilled_order_count=order_metrics["fulfilled_order_count"],
            on_time_delivery_count=order_metrics["on_time_delivery_count"],
            shipping_observation_count=order_metrics["shipping_observation_count"],
            shipping_days_sum=order_metrics["shipping_days_sum"],
            shipping_days_sumsq=order_metrics["shipping_days_sumsq"],
            cancellation_count=order_metrics["cancellation_count"],
            delayed_delivery_count=order_metrics["delayed_delivery_count"],
            daily_order_counts=daily_order_counts,
            monthly_revenues=monthly_revenues,
            customer_revenue=customer_revenue,
            product_revenue=[],
            category_revenue=[],
            distinct_products=0,
            distinct_categories=0,
            currency_codes=[],
            missing_required=missing_required,
            total_source_rows=total_source_rows,
        )

    async def _order_metrics(self, workspace_id, start: datetime, end: datetime) -> dict[str, int | float]:
        stmt = select(
            func.count(Order.id),
            func.coalesce(func.sum(case((Order.status.in_(list(FULFILLMENT_STATUSES)), 1), else_=0)), 0),
            func.coalesce(func.sum(case((Order.status == OrderStatus.DELIVERED, 1), else_=0)), 0),
            func.coalesce(func.sum(case((Order.status == OrderStatus.CANCELLED, 1), else_=0)), 0),
            func.coalesce(func.sum(case((Order.status == OrderStatus.DELIVERED, 1), else_=0)), 0),
            func.coalesce(func.sum(case((Order.shipping_days.is_not(None), 1), else_=0)), 0),
            func.coalesce(func.sum(func.coalesce(Order.shipping_days, 0)), 0),
            func.coalesce(func.sum(func.coalesce(Order.shipping_days, 0) * func.coalesce(Order.shipping_days, 0)), 0),
            func.count(distinct(Order.customer_id)),
            func.coalesce(func.sum(case((Order.shipping_days.is_not(None) & (Order.shipping_days > 0), 1), else_=0)), 0),
        ).where(
            Order.workspace_id == workspace_id,
            Order.order_date >= start,
            Order.order_date < end,
        )
        result = await self.session.execute(stmt)
        row = result.one()
        return {
            "order_count": int(row[0] or 0),
            "fulfilled_order_count": int(row[1] or 0),
            "on_time_delivery_count": int(row[2] or 0),
            "cancellation_count": int(row[3] or 0),
            "shipping_observation_count": int(row[5] or 0),
            "shipping_days_sum": float(row[6] or 0.0),
            "shipping_days_sumsq": float(row[7] or 0.0),
            "active_customer_count": int(row[8] or 0),
            "delayed_delivery_count": int(row[9] or 0),
        }

    async def _transaction_metrics(self, workspace_id, start: datetime, end: datetime) -> dict[str, int | float]:
        stmt = select(
            func.count(Transaction.id),
            func.coalesce(func.sum(case((Transaction.payment_status.in_(list(SUCCESS_STATUSES)), Transaction.amount), else_=0)), 0),
            func.coalesce(func.sum(case((Transaction.payment_status.in_(list(SUCCESS_STATUSES)), 1), else_=0)), 0),
            func.coalesce(func.sum(case((Transaction.payment_status == PaymentStatus.FAILED, 1), else_=0)), 0),
        ).where(
            Transaction.workspace_id == workspace_id,
            Transaction.transaction_date >= start,
            Transaction.transaction_date < end,
        )
        result = await self.session.execute(stmt)
        row = result.one()
        return {
            "transaction_count": int(row[0] or 0),
            "gross_revenue": float(row[1] or 0.0),
            "transaction_success_count": int(row[2] or 0),
            "transaction_failure_count": int(row[3] or 0),
        }

    async def _refund_metrics(self, workspace_id, start: datetime, end: datetime) -> dict[str, int | float]:
        stmt = select(
            func.count(Refund.id),
            func.coalesce(func.sum(Refund.refund_amount), 0),
        ).where(
            Refund.workspace_id == workspace_id,
            Refund.refund_date >= start,
            Refund.refund_date < end,
        )
        result = await self.session.execute(stmt)
        row = result.one()
        return {"refund_count": int(row[0] or 0), "refund_amount": float(row[1] or 0.0)}

    async def _customer_metrics(self, workspace_id, start: datetime, end: datetime) -> dict[str, int]:
        customer_ids = select(distinct(Order.customer_id)).where(
            Order.workspace_id == workspace_id,
            Order.order_date >= start,
            Order.order_date < end,
        ).subquery()
        repeat_stmt = select(func.count()).select_from(
            select(Order.customer_id, func.count(Order.id).label("cnt"))
            .where(
                Order.workspace_id == workspace_id,
                Order.order_date >= start,
                Order.order_date < end,
            )
            .group_by(Order.customer_id)
            .having(func.count(Order.id) > 1)
            .subquery()
        )
        new_stmt = select(func.count(Customer.id)).where(
            Customer.workspace_id == workspace_id,
            Customer.signup_date >= start,
            Customer.signup_date < end,
        )
        count_stmt = select(func.count()).select_from(customer_ids)
        active_stmt = select(func.count(distinct(Order.customer_id))).where(
            Order.workspace_id == workspace_id,
            Order.order_date >= start,
            Order.order_date < end,
        )
        results = await self.session.execute(count_stmt)
        active_results = await self.session.execute(active_stmt)
        repeat_results = await self.session.execute(repeat_stmt)
        new_results = await self.session.execute(new_stmt)
        return {
            "customer_count": int(results.scalar_one() or 0),
            "active_customer_count": int(active_results.scalar_one() or 0),
            "repeat_customer_count": int(repeat_results.scalar_one() or 0),
            "new_customer_count": int(new_results.scalar_one() or 0),
        }

    async def _review_metrics(self, workspace_id, start: datetime, end: datetime) -> dict[str, int | float | None]:
        stmt = select(
            func.count(Review.id),
            func.avg(Review.rating),
            func.coalesce(func.sum(case((Review.rating <= 2, 1), else_=0)), 0),
        ).where(
            Review.workspace_id == workspace_id,
            Review.review_date >= start,
            Review.review_date < end,
        )
        result = await self.session.execute(stmt)
        row = result.one()
        return {
            "review_count": int(row[0] or 0),
            "average_review_rating": float(row[1]) if row[1] is not None else None,
            "negative_review_count": int(row[2] or 0),
        }

    async def _daily_order_counts(self, workspace_id, start: datetime, end: datetime) -> list[int]:
        stmt = (
            select(func.date(Order.order_date).label("d"), func.count(Order.id))
            .where(Order.workspace_id == workspace_id, Order.order_date >= start, Order.order_date < end)
            .group_by(func.date(Order.order_date))
            .order_by(func.date(Order.order_date))
        )
        result = await self.session.execute(stmt)
        return [int(row[1] or 0) for row in result.all()]

    async def _monthly_revenues(self, workspace_id, start: datetime, end: datetime) -> list[float]:
        stmt = (
            select(func.date_trunc("month", Transaction.transaction_date).label("m"), func.coalesce(func.sum(Transaction.amount), 0))
            .where(Transaction.workspace_id == workspace_id, Transaction.transaction_date >= start, Transaction.transaction_date < end)
            .group_by(func.date_trunc("month", Transaction.transaction_date))
            .order_by(func.date_trunc("month", Transaction.transaction_date))
        )
        result = await self.session.execute(stmt)
        return [float(row[1] or 0.0) for row in result.all()]

    async def _customer_revenue_distribution(self, workspace_id, start: datetime, end: datetime) -> list[DistributionPoint]:
        stmt = (
            select(Order.customer_id.label("customer_id"), func.coalesce(func.sum(Order.total_amount), 0), func.count(Order.id))
            .where(Order.workspace_id == workspace_id, Order.order_date >= start, Order.order_date < end)
            .group_by(Order.customer_id)
        )
        result = await self.session.execute(stmt)
        rows = []
        for row in result.all():
            rows.append(DistributionPoint(key=str(row[0]), revenue=float(row[1] or 0.0), count=int(row[2] or 0)))
        return rows
