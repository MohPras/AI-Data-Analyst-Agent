import pytest

from pydantic import ValidationError
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.common import (
    SuccessResponse,
    ErrorDetail,
    ErrorResponse,
    PaginationParams,
    PaginationMeta,
    PaginatedResponse,
)
from app.schemas.health import HealthResponse


client = TestClient(app)


def test_success_response():
    response = SuccessResponse[dict](
        data={"filename": "sales.csv"}
    )

    assert response.success is True
    assert response.message == "Success"
    assert response.data["filename"] == "sales.csv"


def test_success_response_invalid_status():
    with pytest.raises(ValidationError):
        SuccessResponse[dict](
            success=False,
            data={}
        )


def test_error_response():
    response = ErrorResponse(
        message="Dataset not found",
        code="DATASET_NOT_FOUND",
        details=[
            ErrorDetail(
                field="filename",
                message="File does not exist"
            )
        ]
    )

    assert response.success is False
    assert response.code == "DATASET_NOT_FOUND"
    assert len(response.details) == 1


def test_error_response_default_details():
    response = ErrorResponse(
        message="Internal error",
        code="INTERNAL_ERROR"
    )

    assert response.details == []


def test_pagination_default():
    params = PaginationParams()

    assert params.page == 1
    assert params.page_size == 10


def test_pagination_valid():
    params = PaginationParams(
        page=2,
        page_size=20
    )

    assert params.page == 2
    assert params.page_size == 20


@pytest.mark.parametrize(
    "page,page_size",
    [
        (0, 10),
        (-1, 10),
        (1, 0),
        (1, 101),
    ]
)
def test_pagination_invalid(page, page_size):
    with pytest.raises(ValidationError):
        PaginationParams(
            page=page,
            page_size=page_size
        )


def test_pagination_metadata():
    metadata = PaginationMeta(
        page=1,
        page_size=10,
        total_items=25,
        total_pages=3
    )

    assert metadata.total_items == 25
    assert metadata.total_pages == 3


def test_paginated_response():
    response = PaginatedResponse[str](
        data=["sales.csv", "sales.xlsx"],
        pagination=PaginationMeta(
            page=1,
            page_size=10,
            total_items=2,
            total_pages=1
        )
    )

    assert response.success is True
    assert len(response.data) == 2
    assert response.pagination.total_items == 2


def test_health_response():
    response = HealthResponse(
        status="healthy",
        service="DataPilot AI",
        version="0.1.0",
        environment="development"
    )

    assert response.status == "healthy"


def test_health_response_invalid_status():
    with pytest.raises(ValidationError):
        HealthResponse(
            status="invalid",
            service="DataPilot AI",
            version="0.1.0",
            environment="development"
        )


def test_health_response_missing_field():
    with pytest.raises(ValidationError):
        HealthResponse(
            status="healthy",
            service="DataPilot AI"
        )


def test_health_endpoint_response_schema():
    response = client.get("/api/v1/health")

    assert response.status_code == 200

    validated = HealthResponse.model_validate(
        response.json()
    )

    assert validated.status == "healthy"


def test_health_openapi_schema():
    response = client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()
    schemas = schema["components"]["schemas"]

    assert "HealthResponse" in schemas

    properties = schemas["HealthResponse"]["properties"]

    assert "status" in properties
    assert "service" in properties
    assert "version" in properties
    assert "environment" in properties

    assert properties["status"]["const"] == "healthy"

    response_schema = schema["paths"]["/api/v1/health"][
        "get"
    ]["responses"]["200"]["content"]["application/json"]["schema"]

    assert response_schema["$ref"] == (
        "#/components/schemas/HealthResponse"
    )