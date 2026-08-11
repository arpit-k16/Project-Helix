from __future__ import annotations

import csv
from datetime import UTC, datetime
from io import TextIOWrapper
from typing import BinaryIO, IO, Iterable, List

from app.ingestion.inspector import inspect_csv
from app.ingestion.mapper import ColumnMapper, mapping_confidence_label
from app.ingestion.validator import Validator, ValidationErrorItem
from app.ingestion.normalizer import normalize_row
from app.repositories.data_source import DataSourceRepository
from app.repositories.ingestion_job import IngestionJobRepository
from app.repositories.ingestion_error import IngestionErrorRepository
from app.repositories.customer import CustomerRepository
from app.repositories.product import ProductRepository
from app.repositories.order import OrderRepository
from app.repositories.transaction import TransactionRepository
from app.repositories.refund import RefundRepository
from app.repositories.review import ReviewRepository
from app.services.base import ApplicationService
from app.domain.exceptions import ValidationException


class IngestionOrchestrator(ApplicationService):
    def __init__(
        self,
        *,
        data_sources: DataSourceRepository,
        jobs: IngestionJobRepository,
        errors: IngestionErrorRepository,
        customers: CustomerRepository,
        products: ProductRepository | None = None,
        orders: OrderRepository | None = None,
        transactions: TransactionRepository | None = None,
        refunds: RefundRepository | None = None,
        reviews: ReviewRepository | None = None,
        storage=None,
        transaction_manager=None,
    ) -> None:
        super().__init__(transaction_manager)
        self.data_sources = data_sources
        self.jobs = jobs
        self.errors = errors
        self.customers = customers
        self.products = products
        self.orders = orders
        self.transactions = transactions
        self.refunds = refunds
        self.reviews = reviews
        self.storage = storage
        self.mapper = ColumnMapper()
        self.validator = Validator(required_fields=["customer_id"])

    async def inspect(self, data_source, file_id: str | None) -> dict:
        # open file and run inspector
        if not file_id:
            file_id = data_source.file_id
        with self.storage.open(file_id) as fh:
            text = TextIOWrapper(fh, encoding="utf-8")
            result = inspect_csv(text)
        # update data_source
        data_source.row_count = result.get("row_count_estimate")
        data_source.column_count = result.get("column_count")
        await self.data_sources.update(data_source.id, {"row_count": data_source.row_count, "column_count": data_source.column_count, "schema_json": result})
        return result

    async def detect_mapping(self, data_source, file_id: str | None) -> dict:
        if not file_id:
            file_id = data_source.file_id
        with self.storage.open(file_id) as fh:
            text = TextIOWrapper(fh, encoding="utf-8")
            reader = csv.DictReader(text)
            cols = reader.fieldnames or []
        mapping = self.mapper.map_columns(cols)
        await self.data_sources.update(data_source.id, {"mapping_json": {"detected": mapping}})
        return {"detected": mapping}

    async def validate(self, data_source, file_id: str | None, ingestion_job_id: str | None = None) -> dict:
        if not file_id:
            file_id = data_source.file_id
        # stream rows, apply detected mapping to canonical fields, validate each
        mapping = (data_source.mapping_json or {}).get("detected") if data_source.mapping_json else None
        if not mapping:
            raise ValidationException("No mapping detected")
        # build mapping dict
        map_dict = {m["source_column"]: m for m in mapping}
        total = 0
        valid = 0
        invalid = 0
        duplicate = 0
        errors: List[ValidationErrorItem] = []
        batch_cust = []
        seen_codes = set()
        with self.storage.open(file_id) as fh:
            text = TextIOWrapper(fh, encoding="utf-8")
            reader = csv.DictReader(text)
            for i, row in enumerate(reader, start=1):
                total += 1
                # map
                canonical_row = {}
                for k, v in row.items():
                    m = map_dict.get(k)
                    if m and m.get("canonical_field"):
                        canonical_row[m["canonical_field"]] = v
                # check duplicates by customer_id
                cust_code = canonical_row.get("customer_id")
                if cust_code in seen_codes:
                    duplicate += 1
                    errors.append(ValidationErrorItem(i, "customer_id", "duplicate", "Duplicate customer code", cust_code))
                    continue
                seen_codes.add(cust_code)
                ok, row_errors = self.validator.validate_row(i, canonical_row)
                if not ok:
                    invalid += 1
                    errors.extend(row_errors)
                else:
                    valid += 1
                    batch_cust.append(canonical_row)
        # persist errors
        for e in errors[:1000]:
            await self.errors.create({
                "ingestion_job_id": ingestion_job_id,
                "row_number": e.row_number,
                "field": e.field,
                "error_code": e.code,
                "message": e.message,
                "raw_value": e.raw_value,
                "created_at": datetime.now(UTC),
            })
        summary = {
            "total_rows": total,
            "valid_rows": valid,
            "invalid_rows": invalid,
            "duplicate_rows": duplicate,
            "errors_count": len(errors),
        }
        await self.data_sources.update(data_source.id, {"validation_summary": summary})
        # update job stats if available
        if ingestion_job_id:
            try:
                await self.jobs.update(ingestion_job_id, {"rows_processed": total, "rows_failed": invalid + duplicate, "error_count": len(errors)})
            except Exception:
                pass
        return summary

    async def normalize_and_persist(self, data_source, file_id: str | None, *, ingestion_job_id: str | None = None, chunk_size: int = 100) -> dict:
        if not file_id:
            file_id = data_source.file_id
        mapping = (data_source.mapping_json or {}).get("detected") if data_source.mapping_json else None
        if not mapping:
            raise ValidationException("No mapping detected")
        map_dict = {m["source_column"]: m for m in mapping}
        total = 0
        persisted = 0
        failed = 0
        batches = {
            "customers": [],
            "products": [],
            "orders": [],
            "transactions": [],
            "refunds": [],
            "reviews": [],
        }
        with self.storage.open(file_id) as fh:
            text = TextIOWrapper(fh, encoding="utf-8")
            reader = csv.DictReader(text)
            for i, row in enumerate(reader, start=1):
                total += 1
                canonical_row = {}
                for k, v in row.items():
                    m = map_dict.get(k)
                    if m and m.get("canonical_field"):
                        canonical_row[m["canonical_field"]] = v
                norm = normalize_row(canonical_row)
                # customers
                if norm.get("customer_id"):
                    batches["customers"].append(
                        {
                            "merchant_id": data_source.merchant_id,
                            "workspace_id": data_source.workspace_id,
                            "customer_code": norm.get("customer_id"),
                            "first_name": norm.get("first_name"),
                            "last_name": norm.get("last_name"),
                            "email": norm.get("email"),
                            "city": norm.get("city"),
                            "state": norm.get("state"),
                            "country": norm.get("country"),
                            "signup_date": norm.get("signup_date"),
                        }
                    )
                # products
                if norm.get("product_id"):
                    batches["products"].append(
                        {
                            "workspace_id": data_source.workspace_id,
                            "merchant_id": data_source.merchant_id,
                            "product_code": norm.get("product_id"),
                            "name": norm.get("product_name"),
                            "category": norm.get("category"),
                        }
                    )
                # orders
                if norm.get("order_id"):
                    batches["orders"].append(
                        {
                            "workspace_id": data_source.workspace_id,
                            "merchant_id": data_source.merchant_id,
                            "order_code": norm.get("order_id"),
                            "customer_code": norm.get("customer_id"),
                            "order_date": norm.get("order_date"),
                            "total_amount": norm.get("total_amount"),
                        }
                    )
                # transactions
                if norm.get("transaction_id"):
                    batches["transactions"].append(
                        {
                            "workspace_id": data_source.workspace_id,
                            "merchant_id": data_source.merchant_id,
                            "transaction_code": norm.get("transaction_id"),
                            "order_code": norm.get("order_id"),
                            "amount": norm.get("total_amount"),
                            "transaction_date": norm.get("order_date"),
                        }
                    )
                # refunds
                if norm.get("refund_id"):
                    batches["refunds"].append(
                        {
                            "workspace_id": data_source.workspace_id,
                            "merchant_id": data_source.merchant_id,
                            "refund_code": norm.get("refund_id"),
                            "transaction_code": norm.get("transaction_id"),
                            "amount": norm.get("refund_amount"),
                            "refund_date": norm.get("order_date"),
                        }
                    )
                # reviews
                if norm.get("review_id"):
                    batches["reviews"].append(
                        {
                            "workspace_id": data_source.workspace_id,
                            "merchant_id": data_source.merchant_id,
                            "review_code": norm.get("review_id"),
                            "product_code": norm.get("product_id"),
                            "rating": norm.get("rating"),
                            "comment": norm.get("review_text"),
                        }
                    )
                # flush batches when reaching chunk_size
                for name, rows in list(batches.items()):
                    if len(rows) >= chunk_size:
                        try:
                            repo = getattr(self, name)
                            await repo.bulk_create(rows)
                            persisted += len(rows)
                        except Exception:
                            failed += len(rows)
                        batches[name] = []
                # update job progress occasionally
                if ingestion_job_id and i % (chunk_size * 2) == 0:
                    try:
                        await self.jobs.update(ingestion_job_id, {"rows_processed": i, "progress": int((i / (data_source.row_count or max(1, i))) * 100)})
                    except Exception:
                        pass
        # flush remaining
        for name, rows in batches.items():
            if rows:
                try:
                    repo = getattr(self, name)
                    await repo.bulk_create(rows)
                    persisted += len(rows)
                except Exception:
                    failed += len(rows)
        result = {"rows": total, "persisted": persisted, "failed": failed}
        await self.data_sources.update(data_source.id, {"status": "completed" if failed == 0 else "failed"})
        # finalize job
        if ingestion_job_id:
            try:
                await self.jobs.update(ingestion_job_id, {"status": "completed" if failed == 0 else "failed", "rows_processed": total, "rows_failed": failed, "progress": 100, "completed_at": datetime.now(UTC)})
            except Exception:
                pass
        return result
