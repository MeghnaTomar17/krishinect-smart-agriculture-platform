"""HTTP-only adapter for the standalone fertilizer recommendation service."""

from __future__ import annotations

from typing import Any

import httpx
from pydantic import ValidationError

from app.schemas.fertilizer_recommendation import FertilizerRecommendationResponse


class FertilizerMLServiceUnavailableError(RuntimeError):
    """The fertilizer service could not be reached within the configured timeout."""


class FertilizerMLServiceInputError(RuntimeError):
    """The fertilizer service rejected a valid-shape client request."""


class FertilizerMLServiceBadResponseError(RuntimeError):
    """The fertilizer service returned an unexpected response contract."""


class FertilizerRecommendationClient:
    """Call the external fertilizer API without importing ML dependencies."""

    def __init__(self, base_url: str, *, timeout_seconds: float = 3.0, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.transport = transport

    async def predict(self, payload: dict[str, Any]) -> FertilizerRecommendationResponse:
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds, transport=self.transport) as client:
                response = await client.post(f"{self.base_url}/predict", json=payload)
        except (httpx.TimeoutException, httpx.TransportError) as error:
            raise FertilizerMLServiceUnavailableError("Fertilizer recommendation service is unavailable") from error

        if response.status_code == 422:
            raise FertilizerMLServiceInputError("Fertilizer recommendation service rejected the request")
        if response.status_code >= 500:
            raise FertilizerMLServiceBadResponseError("Fertilizer recommendation service failed")
        if response.status_code != 200:
            raise FertilizerMLServiceBadResponseError("Fertilizer recommendation service returned an unexpected status")
        try:
            return FertilizerRecommendationResponse.model_validate(response.json())
        except (ValueError, ValidationError) as error:
            raise FertilizerMLServiceBadResponseError("Fertilizer recommendation service returned an invalid response") from error
