from __future__ import annotations

import asyncio
from datetime import datetime, UTC

from app.db.redis import get_redis_client
from app.db.session import AsyncSessionLocal
from app.db.transactions import AsyncTransactionManager
from app.repositories.data_source import DataSourceRepository
from app.repositories.ingestion_job import IngestionJobRepository
from app.repositories.ingestion_error import IngestionErrorRepository
from app.repositories.customer import CustomerRepository
from app.repositories.product import ProductRepository
from app.repositories.order import OrderRepository
from app.repositories.transaction import TransactionRepository
from app.repositories.refund import RefundRepository
from app.repositories.review import ReviewRepository
from app.services.ingestion_orchestrator import IngestionOrchestrator
from app.storage.local import LocalStorageBackend

QUEUE_KEY = "ingestion:queue"


async def process_job(job_id: str) -> None:
    rc = get_redis_client()
    async with AsyncSessionLocal() as session:
        tx = AsyncTransactionManager(session)
        jobs = IngestionJobRepository(session)
        ds_repo = DataSourceRepository(session)
        errors = IngestionErrorRepository(session)
        customers = CustomerRepository(session)
        products = ProductRepository(session)
        orders = OrderRepository(session)
        transactions = TransactionRepository(session)
        refunds = RefundRepository(session)
        reviews = ReviewRepository(session)

        storage = LocalStorageBackend()

        orchestrator = IngestionOrchestrator(
            data_sources=ds_repo,
            jobs=jobs,
            errors=errors,
            customers=customers,
            products=products,
            orders=orders,
            transactions=transactions,
            refunds=refunds,
            reviews=reviews,
            storage=storage,
            transaction_manager=tx,
        )

        # load job
        job = await jobs.get_by_id(job_id)
        if job is None:
            return
        try:
            await jobs.update(job.id, {"status": "running", "started_at": datetime.now(UTC), "stage": "inspection"})
            ds = await ds_repo.get_by_id(job.data_source_id)
            # run inspection
            await orchestrator.inspect(ds, None)
            await jobs.update(job.id, {"stage": "mapping", "progress": 10})
            # mapping
            await orchestrator.detect_mapping(ds, None)
            await jobs.update(job.id, {"stage": "validation", "progress": 30})
            # validation
            summary = await orchestrator.validate(ds, None, ingestion_job_id=str(job.id))
            await jobs.update(job.id, {"stage": "normalization", "progress": 60, "rows_processed": summary.get("total_rows", 0), "rows_failed": summary.get("invalid_rows", 0)})
            # normalization and persistence
            await jobs.update(job.id, {"stage": "persistence", "progress": 70})
            result = await orchestrator.normalize_and_persist(ds, None, ingestion_job_id=str(job.id))
            # finalize
            await jobs.update(job.id, {"stage": "finalization", "progress": 100, "status": "completed", "completed_at": datetime.now(UTC)})
        except Exception as exc:  # pragma: no cover - runtime
            await jobs.update(job.id, {"status": "failed", "error_summary": {"error": str(exc)}})


async def run_worker() -> None:
    rc = get_redis_client()
    while True:
        try:
            item = await rc.brpop(QUEUE_KEY, timeout=5)
            if not item:
                await asyncio.sleep(1)
                continue
            # item is tuple (queue, job_id)
            _, job_id = item
            await process_job(job_id)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1)


if __name__ == "__main__":
    try:
        asyncio.run(run_worker())
    except KeyboardInterrupt:
        pass
