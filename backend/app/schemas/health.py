from pydantic import BaseModel
from typing import Literal


class HealthResponse(BaseModel):
    """Response schema untuk health endpoint."""

    status: Literal["healthy"]
    service: str
    version: str
    environment: str
