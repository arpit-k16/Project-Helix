from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import auth, datasets, features, health

router = APIRouter()
router.include_router(health.router, prefix="/health", tags=["health"])
router.include_router(auth.router, prefix="/auth", tags=["auth"])
router.include_router(datasets.router, prefix="/datasets", tags=["datasets"])
router.include_router(features.router, prefix="/features", tags=["features"])
