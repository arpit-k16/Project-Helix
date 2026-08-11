from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies.auth import get_current_active_user, get_current_workspace
from app.dependencies.repositories import get_feature_job_repository
from app.dependencies.services import get_feature_engine
from app.db.redis import get_redis_client
from app.genome_engine.registry import registry
from app.schemas.feature import FeatureCalculateRequest, FeatureJobResponse
from app.services.feature_engine import FeatureEngine
from app.repositories.feature_job import FeatureJobRepository
from app.workers.feature_worker import QUEUE_KEY

router = APIRouter()


@router.get("")
async def list_feature_definitions(current_user=Depends(get_current_active_user)) -> list[dict]:
    return [
        {
            "name": fd.name,
            "domain": fd.domain,
            "description": fd.description,
            "formula": fd.formula,
            "required_fields": fd.required_fields,
            "supported_windows": fd.supported_windows,
            "feature_type": fd.feature_type,
            "version": fd.version,
            "limitations": fd.limitations,
        }
        for fd in registry.list_all()
    ]


@router.get("/summary")
async def features_summary(
    current_user=Depends(get_current_active_user),
    current_workspace=Depends(get_current_workspace),
    feature_engine: FeatureEngine = Depends(get_feature_engine),
) -> dict:
    return await feature_engine.summarize(current_workspace.id)


@router.get("/{feature_name}")
async def get_feature_definition(feature_name: str, current_user=Depends(get_current_active_user)) -> dict:
    defs = registry.get_all(feature_name)
    if not defs:
        raise HTTPException(status_code=404, detail="Feature not found")
    if len(defs) == 1:
        fd = defs[0]
        return {
            "name": fd.name,
            "domain": fd.domain,
            "description": fd.description,
            "formula": fd.formula,
            "required_fields": fd.required_fields,
            "supported_windows": fd.supported_windows,
            "feature_type": fd.feature_type,
            "version": fd.version,
            "limitations": fd.limitations,
        }
    return {
        "name": feature_name,
        "definitions": [
            {
                "domain": fd.domain,
                "description": fd.description,
                "formula": fd.formula,
                "required_fields": fd.required_fields,
                "supported_windows": fd.supported_windows,
                "feature_type": fd.feature_type,
                "version": fd.version,
                "limitations": fd.limitations,
            }
            for fd in defs
        ],
    }


@router.post("/calculate")
async def calculate_feature(
    request: FeatureCalculateRequest,
    current_user=Depends(get_current_active_user),
    current_workspace=Depends(get_current_workspace),
    feature_engine: FeatureEngine = Depends(get_feature_engine),
    job_repo: FeatureJobRepository = Depends(get_feature_job_repository),
) -> object:
    if request.background or request.feature_name is None:
        job = await job_repo.create(
            {
                "workspace_id": current_workspace.id,
                "requested_by": current_user.id,
                "status": "queued",
                "feature_name": request.feature_name,
                "feature_version": None,
                "time_window": request.time_window,
                "progress": 0,
                "features_processed": 0,
                "request_json": {
                    "features": [request.feature_name] if request.feature_name else list(dict.fromkeys(fd.name for fd in registry.list_all()))
                },
            }
        )
        redis = get_redis_client()
        await redis.lpush(QUEUE_KEY, str(job.id))
        return {"job_id": job.id, "status": "queued"}

    evidence = await feature_engine.calculate(request.feature_name, current_workspace.id, request.time_window)
    return evidence.to_dict()


@router.get("/jobs/{job_id}", response_model=FeatureJobResponse)
async def get_job(
    job_id: UUID,
    current_user=Depends(get_current_active_user),
    current_workspace=Depends(get_current_workspace),
    job_repo: FeatureJobRepository = Depends(get_feature_job_repository),
):
    job = await job_repo.get_by_id_for_workspace(job_id, current_workspace.id)
    if job is None:
        raise HTTPException(status_code=404, detail="Feature job not found")
    return FeatureJobResponse.model_validate(job)


@router.post("/jobs/{job_id}/cancel")
async def cancel_job(
    job_id: UUID,
    current_user=Depends(get_current_active_user),
    current_workspace=Depends(get_current_workspace),
    job_repo: FeatureJobRepository = Depends(get_feature_job_repository),
):
    job = await job_repo.get_by_id_for_workspace(job_id, current_workspace.id)
    if job is None:
        raise HTTPException(status_code=404, detail="Feature job not found")
    await job_repo.update(job.id, {"status": "canceled", "completed_at": datetime.now(UTC), "error": "Canceled by user"})
    return {"status": "canceled"}
