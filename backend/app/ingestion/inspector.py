from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
from typing import IO

from app.ingestion.csv_reader import stream_csv_rows


def inspect_csv(stream: IO[str], sample_limit: int = 1000) -> dict:
    # Lightweight inspection: column names, row_count (approx), types, nulls, sample values
    rows = 0
    cols = []
    samples = defaultdict(list)
    null_counts = Counter()
    unique_sets = defaultdict(set)

    for row in stream_csv_rows(stream):
        if rows == 0:
            cols = list(row.keys())
        rows += 1
        for k, v in row.items():
            if v is None or v == "":
                null_counts[k] += 1
            else:
                if len(samples[k]) < 5:
                    samples[k].append(v)
                unique_sets[k].add(v)
        if rows >= sample_limit:
            break

    result = {
        "row_count_estimate": rows,
        "column_count": len(cols),
        "columns": [],
        "sample_values_limited": {k: samples[k] for k in samples},
    }
    for c in cols:
        result["columns"].append(
            {
                "column": c,
                "null_count": null_counts.get(c, 0),
                "unique_count_estimate": len(unique_sets.get(c, set())),
            }
        )
    return result
