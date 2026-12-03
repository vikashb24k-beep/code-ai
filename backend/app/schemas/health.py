"""Health check response schema."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response model for the service health endpoint."""

    status: Literal["ok"]
    app_name: str
    version: str
    environment: str
    local_only: bool
    timestamp: datetime
