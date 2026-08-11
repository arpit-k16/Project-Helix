from __future__ import annotations

import re
from typing import Dict, List, Tuple

# Canonical fields across entities
CANONICAL_FIELDS = {
    "customer_id": ["customer_id", "customerid", "cust_id", "customer_no", "customer_code", "external_customer_id"],
    "first_name": ["first_name", "firstname", "first"],
    "last_name": ["last_name", "lastname", "last"],
    "email": ["email", "email_address"],
    "city": ["city"],
    "state": ["state", "province"],
    "country": ["country", "country_code"],
    "signup_date": ["signup_date", "created_at", "created"],
    # Orders
    "order_id": ["order_id", "orderid", "order_no"],
    "order_date": ["order_date", "orderdate", "order_dt"],
    "total_amount": ["total_amount", "total", "amt", "amount"],
    # Transactions
    "transaction_id": ["transaction_id", "tx_id", "transactionid"],
}


def normalize_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


class ColumnMapper:
    def __init__(self, canonical_fields: Dict[str, List[str]] | None = None) -> None:
        self.canonical = canonical_fields or CANONICAL_FIELDS
        # Build reverse alias map
        self.alias_map: Dict[str, str] = {}
        for canon, aliases in self.canonical.items():
            for a in aliases:
                self.alias_map[normalize_name(a)] = canon

    def map_columns(self, columns: List[str]) -> List[dict]:
        results: List[dict] = []
        for col in columns:
            n = normalize_name(col)
            entry = {"source_column": col, "canonical_field": None, "confidence": 0.0, "mapping_method": None}
            # exact alias
            if n in self.alias_map:
                entry.update({"canonical_field": self.alias_map[n], "confidence": 0.99, "mapping_method": "alias"})
                results.append(entry)
                continue
            # normalized match by removing separators
            for canon in self.canonical:
                norm_aliases = [normalize_name(a) for a in self.canonical[canon]]
                if n in norm_aliases:
                    entry.update({"canonical_field": canon, "confidence": 0.95, "mapping_method": "normalized"})
                    break
            if entry["canonical_field"]:
                results.append(entry)
                continue
            # token overlap heuristic
            best = (None, 0.0)
            tokens = set(re.split(r"[^a-z0-9]+", n))
            for canon, aliases in self.canonical.items():
                for a in aliases:
                    atoks = set(re.split(r"[^a-z0-9]+", normalize_name(a)))
                    common = tokens.intersection(atoks)
                    if not common:
                        continue
                    score = len(common) / max(1, len(atoks.union(tokens)))
                    if score > best[1]:
                        best = (canon, score)
            if best[0]:
                # scale score to confidence
                conf = 0.6 + best[1] * 0.4
                entry.update({"canonical_field": best[0], "confidence": round(conf, 2), "mapping_method": "heuristic"})
            results.append(entry)
        return results


def mapping_confidence_label(conf: float) -> str:
    if conf >= 0.9:
        return "AUTO_ACCEPT"
    if conf >= 0.7:
        return "REVIEW_RECOMMENDED"
    return "REQUIRES_USER_MAPPING"
