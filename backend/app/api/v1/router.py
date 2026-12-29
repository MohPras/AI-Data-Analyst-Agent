from fastapi import APIRouter

from app.api.v1.endpoints import health, datasets, preprocessing, analysis, visualization, downloads, agent, dataset_delete, workflows

router = APIRouter(prefix="/v1")

router.include_router(health.router)
router.include_router(datasets.router)
router.include_router(preprocessing.router)
router.include_router(analysis.router)
router.include_router(visualization.router)
router.include_router(downloads.router)
router.include_router(agent.router)
router.include_router(dataset_delete.router)
router.include_router(workflows.router)
