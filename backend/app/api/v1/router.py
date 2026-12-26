from fastapi import APIRouter

from app.api.v1.endpoints import health, datasets, preprocessing

router = APIRouter(prefix="/v1")

router.include_router(health.router)
router.include_router(datasets.router)
router.include_router(preprocessing.router)
