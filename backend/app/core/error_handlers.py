import logging
from uuid import uuid4

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions import ApplicationError


logger = logging.getLogger("datapilot.api")
MAX_DETAIL_LENGTH = 240
MAX_DETAILS = 10


def request_id(request: Request) -> str:
    value = getattr(request.state, "request_id", None)
    if value:
        return value
    value = str(uuid4())
    request.state.request_id = value
    return value


def _response(request: Request, status_code: int, message: str, code: str, details=None, headers=None):
    safe_details = []
    for item in (details or [])[:MAX_DETAILS]:
        safe_details.append({
            "field": str(item.get("field"))[:80] if item.get("field") else None,
            "message": str(item.get("message", "Invalid request."))[:MAX_DETAIL_LENGTH],
            "type": str(item.get("type"))[:80] if item.get("type") else None,
        })
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "message": message[:MAX_DETAIL_LENGTH], "detail": message[:MAX_DETAIL_LENGTH], "code": code, "details": safe_details, "request_id": request_id(request)},
        headers=headers,
    )


async def application_error_handler(request: Request, exc: ApplicationError):
    logger.warning("request_id=%s code=%s", request_id(request), exc.code)
    return _response(request, exc.status_code, exc.message, exc.code)


async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    mapping = {404: "FILE_NOT_FOUND", 405: "METHOD_NOT_ALLOWED", 413: "FILE_TOO_LARGE"}
    message = exc.detail if isinstance(exc.detail, str) else "Request tidak valid."
    return _response(request, exc.status_code, message, mapping.get(exc.status_code, "HTTP_ERROR"), headers=exc.headers)


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    details = [{"field": ".".join(str(part) for part in error.get("loc", [])), "message": "Invalid value.", "type": error.get("type")} for error in exc.errors()]
    return _response(request, 422, "Request validation failed.", "VALIDATION_ERROR", details)


async def unexpected_exception_handler(request: Request, exc: Exception):
    logger.exception("request_id=%s unexpected_internal_error", request_id(request))
    return _response(request, 500, "Internal server error.", "INTERNAL_SERVER_ERROR")
