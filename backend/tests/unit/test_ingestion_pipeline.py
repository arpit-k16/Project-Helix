from app.ingestion.mapper import ColumnMapper, mapping_confidence_label
from app.ingestion.validator import Validator
from app.ingestion.normalizer import normalize_row


def test_column_mapper_basic():
    mapper = ColumnMapper()
    cols = ["cust_id", "first name", "order_dt", "amt", "email_address"]
    mapped = mapper.map_columns(cols)
    assert any(m["canonical_field"] == "customer_id" for m in mapped)
    assert any(m["canonical_field"] == "first_name" for m in mapped)
    assert any(m["canonical_field"] == "order_date" for m in mapped)
    assert any(m["canonical_field"] == "total_amount" for m in mapped)


def test_mapping_confidence_labels():
    assert mapping_confidence_label(0.95) == "AUTO_ACCEPT"
    assert mapping_confidence_label(0.8) == "REVIEW_RECOMMENDED"
    assert mapping_confidence_label(0.5) == "REQUIRES_USER_MAPPING"


def test_validator_and_normalizer():
    validator = Validator(required_fields=["customer_id", "email"])
    row = {"customer_id": "C123", "email": " TEST@Example.COM ", "signup_date": "2021-05-01"}
    ok, errors = validator.validate_row(1, row)
    assert ok
    norm = normalize_row(row)
    assert norm["email"] == "test@example.com"
    assert str(norm["signup_date"]).startswith("2021-05-01")
