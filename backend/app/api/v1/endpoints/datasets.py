from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile, Request, status, HTTPException
from uuid import UUID
from typing import List

from app.dependencies.services import get_ingestion_service, get_ingestion_orchestrator
from app.dependencies.auth import get_current_active_user, get_current_workspace
from app.dependencies.repositories import get_data_source_repository, get_ingestion_job_repository
from app.db.redis import get_redis_client
from app.schemas.dataset import UploadResponse, DataSourceResponse, InspectionResponse
from app.repositories.data_source import DataSourceRepository
from app.repositories.ingestion_job import IngestionJobRepository
from app.models.data_source import DataSource

router = APIRouter()


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    request: Request,
    file: UploadFile = File(...),
    current_user=Depends(get_current_active_user),
    current_workspace=Depends(get_current_workspace),
    ingestion_service=Depends(get_ingestion_service),
):
    # Validate content-type and size checked at middleware/NGINX in prod
    contents = await file.read()
    from io import BytesIO

    fileobj = BytesIO(contents)
    return await ingestion_service.upload_csv(
        workspace_id=current_workspace.id, uploaded_file=fileobj, filename=file.filename, created_by=current_user.id
    )


@router.get("", response_model=List[DataSourceResponse])
async def list_datasets(
    current_workspace=Depends(get_current_workspace),
    ds_repo: DataSourceRepository = Depends(get_data_source_repository),
):
    items = await ds_repo.filter_for_workspace(current_workspace.id, filters={})
    return [
        DataSourceResponse(
            id=i.id,
            name=i.name,
            source_type=i.source_type.value if i.source_type else str(i.source_type),
            status=i.status.value if i.status else str(i.status),
            row_count=i.row_count,
            column_count=i.column_count,
            created_at=i.created_at,
            updated_at=i.updated_at,
        )
        for i in items
    ]


@router.get("/{dataset_id}", response_model=DataSourceResponse)
async def get_dataset(
    dataset_id: UUID,
    current_workspace=Depends(get_current_workspace),
    ds_repo: DataSourceRepository = Depends(get_data_source_repository),
):
    ds = await ds_repo.get_by_id_for_workspace(dataset_id, current_workspace.id)
    if ds is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return DataSourceResponse(
        id=ds.id,
        name=ds.name,
        source_type=ds.source_type.value if ds.source_type else str(ds.source_type),
        status=ds.status.value if ds.status else str(ds.status),
        row_count=ds.row_count,
        column_count=ds.column_count,
        created_at=ds.created_at,
        updated_at=ds.updated_at,
    )


@router.get("/{dataset_id}/inspection", response_model=InspectionResponse)
async def get_inspection(
    dataset_id: UUID,
    current_workspace=Depends(get_current_workspace),
    ds_repo: DataSourceRepository = Depends(get_data_source_repository),
    orchestrator=Depends(get_ingestion_orchestrator),
):
    ds = await ds_repo.get_by_id_for_workspace(dataset_id, current_workspace.id)
    if ds is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if not ds.schema_json:
        # run inspection
        return InspectionResponse(data_source_id=ds.id, inspection=await orchestrator.inspect(ds, ds.file_id))
    return InspectionResponse(data_source_id=ds.id, inspection=ds.schema_json)


@router.get("/{dataset_id}/mapping")
async def get_mapping(
    dataset_id: UUID,
    current_workspace=Depends(get_current_workspace),
    ds_repo: DataSourceRepository = Depends(get_data_source_repository),
    orchestrator=Depends(get_ingestion_orchestrator),
):
    ds = await ds_repo.get_by_id_for_workspace(dataset_id, current_workspace.id)
    if ds is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if not ds.mapping_json:
        return await orchestrator.detect_mapping(ds, ds.file_id)
    return ds.mapping_json


@router.put("/{dataset_id}/mapping")
async def save_mapping(
    dataset_id: UUID,
    mapping: dict,
    current_workspace=Depends(get_current_workspace),
    ds_repo: DataSourceRepository = Depends(get_data_source_repository),
):
    ds = await ds_repo.get_by_id_for_workspace(dataset_id, current_workspace.id)
    if ds is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    # store user confirmed mapping under 'confirmed'
    new = dict(ds.mapping_json or {})
    new["confirmed"] = mapping
    await ds_repo.update(ds.id, {"mapping_json": new})
    return {"status": "ok"}


@router.post("/{dataset_id}/validate")
async def run_validation(
    dataset_id: UUID,
    current_workspace=Depends(get_current_workspace),
    ds_repo: DataSourceRepository = Depends(get_data_source_repository),
    orchestrator=Depends(get_ingestion_orchestrator),
):
    ds = await ds_repo.get_by_id_for_workspace(dataset_id, current_workspace.id)
    if ds is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    summary = await orchestrator.validate(ds, ds.file_id)
    return summary


@router.post("/{dataset_id}/process")
async def process_dataset(
    dataset_id: UUID,
    current_workspace=Depends(get_current_workspace),
    ds_repo: DataSourceRepository = Depends(get_data_source_repository),
    job_repo = Depends(get_ingestion_job_repository),
    redis_client = Depends(get_redis_client),
):
    ds = await ds_repo.get_by_id_for_workspace(dataset_id, current_workspace.id)
    if ds is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    # create ingestion job
    job = await job_repo.create({
        "workspace_id": current_workspace.id,
        "data_source_id": ds.id,
        "status": "pending",
    })
    # enqueue job id
    queue_key = "ingestion:queue"
    try:
        rc = redis_client
        # push job id to queue (left push)
        await rc.lpush(queue_key, str(job.id))
    except Exception:
        # fallback: mark job failed
        await job_repo.update(job.id, {"status": "failed", "error_summary": {"error": "redis unavailable"}})
        raise HTTPException(status_code=503, detail="Failed to enqueue job")
    return {"job_id": job.id, "status": "queued"}


@router.get("/{dataset_id}/jobs")
async def list_jobs(
    dataset_id: UUID,
    current_workspace=Depends(get_current_workspace),
    job_repo: IngestionJobRepository = Depends(get_ingestion_job_repository),
):
    jobs = await job_repo.list_for_data_source(dataset_id)
    return jobs


@router.get("/jobs/{job_id}")
async def get_job(
    job_id: UUID,
    current_workspace=Depends(get_current_workspace),
    job_repo: IngestionJobRepository = Depends(get_ingestion_job_repository),
):
    job = await job_repo.get_by_id_for_workspace(job_id, current_workspace.id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.delete("/{dataset_id}")
async def delete_dataset(
    dataset_id: UUID,
    current_workspace=Depends(get_current_workspace),
    ds_repo: DataSourceRepository = Depends(get_data_source_repository),
):
    ds = await ds_repo.get_by_id_for_workspace(dataset_id, current_workspace.id)
    if ds is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    await ds_repo.delete(ds.id)
    return {"status": "deleted"}
