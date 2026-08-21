"""HTTP-only adapter for the standalone crop recommendation ML service."""

from __future__ import annotations

from typing import Any

import httpx
from pydantic import ValidationError

from app.schemas.recommendation import CropRecommendationResponse


class MLServiceUnavailableError(RuntimeError):
    """The ML service could not be reached within the configured timeout."""


class MLServiceBadResponseError(RuntimeError):
    """The ML service responded with an error or an invalid response contract."""


class CropRecommendationClient:
    """Call the ML API without importing models, artifacts, or ML libraries."""

    def __init__(self, base_url: str, *, timeout_seconds: float = 3.0, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.transport = transport

    async def predict(self, payload: dict[str, Any]) -> CropRecommendationResponse:
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds, transport=self.transport) as client:
                response = await client.post(f"{self.base_url}/predict", json=payload)
        except (httpx.TimeoutException, httpx.TransportError) as error:
            raise MLServiceUnavailableError("Crop recommendation service is unavailable") from error
        if response.status_code >= 500:
            raise MLServiceBadResponseError("Crop recommendation service failed")
        if response.status_code != 200:
            raise MLServiceBadResponseError("Crop recommendation service rejected an internal request")
        try:
            return CropRecommendationResponse.model_validate(response.json())
        except (ValueError, ValidationError) as error:
            raise MLServiceBadResponseError("Crop recommendation service returned an invalid response") from error

    async def ready(self) -> bool:
        """Optional diagnostic readiness probe; prediction requests do not invoke it."""

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds, transport=self.transport) as client:
                response = await client.get(f"{self.base_url}/health/ready")
            return response.status_code == 200
        except (httpx.TimeoutException, httpx.TransportError):
            return False
