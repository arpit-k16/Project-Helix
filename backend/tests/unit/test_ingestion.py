from __future__ import annotations

import io
import pytest

from app.ingestion.inspector import inspect_csv


def test_inspect_clean_customers():
    csv_data = """customer_id,first_name,last_name,email,signup_date,city
c1,John,Doe,john.doe@example.com,2020-01-15,New York
c2,Jane,Smith,jane.smith@example.com,2021-06-10,San Francisco
"""
    stream = io.StringIO(csv_data)
    result = inspect_csv(stream)
    assert result["column_count"] == 6
    assert result["row_count_estimate"] >= 2
    assert any(col["column"] == "email" for col in result["columns"])
