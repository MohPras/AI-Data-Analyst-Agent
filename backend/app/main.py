from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.services.dataset_upload_service import MAX_REQUEST_SIZE

from app.core.config import (
    APP_NAME,
    APP_VERSION,
    APP_ENV,
    FRONTEND_URL,
)

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description="Intelligent AI-Powered Data Analysis & Visual Workflow Platform",
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Router
app.include_router(api_router)


@app.middleware("http")
async def enforce_upload_request_limit(request: Request, call_next):
    """Menolak request upload terlalu besar sebelum multipart parsing."""
    upload_path = "/api/v1/datasets/upload"
    if request.url.path == upload_path:
        content_length = request.headers.get("content-length")
        if content_length is not None and int(content_length) > MAX_REQUEST_SIZE:
            return JSONResponse(
                status_code=413,
                content={"detail": "Upload request exceeds the size limit."},
            )
        if content_length is None:
            body = await request.body()
            if len(body) > MAX_REQUEST_SIZE:
                return JSONResponse(
                    status_code=413,
                    content={"detail": "Upload request exceeds the size limit."},
                )
    return await call_next(request)


@app.get("/")
def root():
    return {
        "message": f"Welcome to {APP_NAME}",
        "version": APP_VERSION,
        "environment": APP_ENV,
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": APP_NAME,
    }
