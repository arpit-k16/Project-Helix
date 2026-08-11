from __future__ import annotations

from datetime import datetime, timezone, timedelta


def _base_time() -> datetime:
    return datetime(2026, 8, 11, tzinfo=timezone.utc)


def healthy_business():
    now = _base_time()
    transactions = [{"amount": 100 + i, "date": now - timedelta(days=i % 28), "status": "paid"} for i in range(1, 31)]
    orders = [
        {"id": i, "date": now - timedelta(days=i % 28), "customer_code": f"C{i % 10}", "total_amount": 100 + i, "status": "delivered", "shipping_days": 2}
        for i in range(1, 31)
    ]
    refunds = [{"amount": 5.0, "date": now - timedelta(days=3)} for _ in range(2)]
    customers = [{"customer_code": f"C{i}", "signup_date": now - timedelta(days=40 + i)} for i in range(10)]
    reviews = [{"rating": 4, "date": now - timedelta(days=i)} for i in range(1, 6)]
    return transactions, orders, refunds, customers, reviews


def concentrated_customer_base():
    now = _base_time()
    transactions = [{"amount": 100.0, "date": now - timedelta(days=i % 20), "status": "paid"} for i in range(1, 21)]
    orders = [{"id": i, "date": now - timedelta(days=i % 20), "customer_code": "VIP", "total_amount": 100.0, "status": "delivered", "shipping_days": 1} for i in range(1, 18)]
    orders += [{"id": 100 + i, "date": now - timedelta(days=i % 20), "customer_code": f"C{i}", "total_amount": 50.0, "status": "delivered", "shipping_days": 1} for i in range(1, 4)]
    customers = [{"customer_code": "VIP", "signup_date": now - timedelta(days=50)}]
    return transactions, orders, [], customers, []


def zero_transactions():
    now = _base_time()
    return [], [{"id": 1, "date": now, "customer_code": "C1", "total_amount": 0.0, "status": "pending"}], [], [], []
