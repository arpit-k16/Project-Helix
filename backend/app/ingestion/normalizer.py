from __future__ import annotations

from datetime import datetime
from typing import Any, Dict


def normalize_value(value: Any, *, field_name: str | None = None):
    if value is None:
        return None
    if isinstance(value, str):
        v = value.strip()
        if v == "":
            return None
        # emails lowercased
        if field_name == "email":
            return v.lower()
        # numbers
        if field_name and (field_name.endswith("amount") or field_name in ("total_amount", "subtotal", "price", "cost")):
            try:
                return float(v.replace(",", ""))
            except Exception:
                return None
        # dates: try ISO parse
        if field_name and (field_name.endswith("date") or field_name in ("signup_date", "order_date", "transaction_date", "refund_date", "review_date")):
            try:
                return datetime.fromisoformat(v)
            except Exception:
                # fallback common formats
                for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"):
                    try:
                        return datetime.strptime(v, fmt)
                    except Exception:
                        continue
                return None
        return v
    return value


def normalize_row(row: Dict[str, Any]) -> Dict[str, Any]:
    out = {}
    for k, v in row.items():
        out[k] = normalize_value(v, field_name=k)
    return out
