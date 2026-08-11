from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Dict, List, Tuple

EMAIL_RE = re.compile(r"[^@]+@[^@]+\.[^@]+")


class ValidationErrorItem:
    def __init__(self, row_number: int, field: str | None, code: str, message: str, raw_value: Any | None = None) -> None:
        self.row_number = row_number
        self.field = field
        self.code = code
        self.message = message
        self.raw_value = raw_value

    def to_dict(self) -> Dict[str, Any]:
        return {
            "row_number": self.row_number,
            "field": self.field,
            "error_code": self.code,
            "message": self.message,
            "raw_value": str(self.raw_value) if self.raw_value is not None else None,
        }


class Validator:
    def __init__(self, required_fields: List[str] | None = None) -> None:
        self.required_fields = required_fields or []

    def validate_row(self, row_number: int, row: Dict[str, Any]) -> Tuple[bool, List[ValidationErrorItem]]:
        errors: List[ValidationErrorItem] = []
        # required fields
        for f in self.required_fields:
            if not row.get(f):
                errors.append(ValidationErrorItem(row_number, f, "missing_required", f"Missing required field {f}", None))
        # email
        if "email" in row and row.get("email"):
            if not EMAIL_RE.match(str(row.get("email"))):
                errors.append(ValidationErrorItem(row_number, "email", "invalid_email", "Malformed email", row.get("email")))
        # numeric fields check
        for k, v in row.items():
            if k.endswith("amount") or k in ("total_amount", "subtotal", "price", "cost"):
                if v is not None and v != "":
                    try:
                        float(str(v))
                    except Exception:
                        errors.append(ValidationErrorItem(row_number, k, "invalid_number", "Invalid numeric value", v))
        # date sanity
        for k, v in row.items():
            if k.endswith("date") or k in ("signup_date", "order_date", "transaction_date", "refund_date", "review_date"):
                if v:
                    try:
                        if isinstance(v, str):
                            datetime.fromisoformat(v)
                    except Exception:
                        errors.append(ValidationErrorItem(row_number, k, "invalid_date", "Invalid date format", v))
        ok = len(errors) == 0
        return ok, errors

    def summarize(self, errors: List[ValidationErrorItem]) -> Dict[str, Any]:
        total = len(errors)
        by_field = {}
        for e in errors:
            by_field.setdefault(e.field or "__unknown__", 0)
            by_field[e.field or "__unknown__"] += 1
        return {"error_count": total, "errors_by_field": by_field}
