from __future__ import annotations

import asyncio
from datetime import UTC, datetime

from app.db.redis import get_redis_client
from app.db.session import AsyncSessionLocal
from app.db.transactions import AsyncTransactionManager
from app.genome_engine.registry import registry
from app.genome_engine.sql_data_provider import SQLDataProvider
from app.repositories.feature_evidence import FeatureEvidenceRepository
from app.repositories.feature_job import FeatureJobRepository
from app.services.feature_engine import FeatureEngine

QUEUE_KEY = "features:queue"


async def process_feature_job(job_id: str) -> None:
    async with AsyncSessionLocal() as session:
        tx = AsyncTransactionManager(session)
        jobs = FeatureJobRepository(session)
        evidence = FeatureEvidenceRepository(session)
        provider = SQLDataProvider(session)
        engine = FeatureEngine(provider, evidence)
        job = await jobs.get_by_id(job_id)
        if job is None:
            return
        try:
            if str(job.status) == "canceled":
                return
            await jobs.update(job.id, {"status": "running", "started_at": datetime.now(UTC), "progress": 0, "error": None})
            requested = []
            if job.request_json and isinstance(job.request_json, dict):
                requested = list(dict.fromkeys(job.request_json.get("features") or []))
            if not requested:
                requested = [job.feature_name] if job.feature_name else list(dict.fromkeys(fd.name for fd in registry.list_all()))
            total = max(1, len(requested))
            processed = 0
            for feature_name in requested:
                if feature_name is None:
                    continue
                if str(job.status) == "canceled":
                    await jobs.update(job.id, {"status": "canceled", "completed_at": datetime.now(UTC)})
                    return
                await engine.calculate(feature_name, job.workspace_id, job.time_window)
                processed += 1
                await jobs.update(job.id, {"features_processed": processed, "progress": int((processed / total) * 100)})
            await jobs.update(job.id, {"status": "completed", "completed_at": datetime.now(UTC), "progress": 100})
        except Exception as exc:  # pragma: no cover - runtime path
            await jobs.update(job.id, {"status": "failed", "completed_at": datetime.now(UTC), "error": str(exc)})
            raise


async def run_worker() -> None:
    redis = get_redis_client()
    while True:
        item = await redis.brpop(QUEUE_KEY, timeout=5)
        if item is None:
            await asyncio.sleep(1)
            continue
        _, job_id = item
        await process_feature_job(job_id)


if __name__ == "__main__":
    try:
        asyncio.run(run_worker())
    except KeyboardInterrupt:
        pass
