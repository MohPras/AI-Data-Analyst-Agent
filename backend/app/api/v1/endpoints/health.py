from fastapi import APIRouter

from app.core.config import APP_NAME, APP_VERSION, APP_ENV
from app.schemas.health import HealthResponse


router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="healthy",
        service=APP_NAME,
        version=APP_VERSION,
        environment=APP_ENV,
    )