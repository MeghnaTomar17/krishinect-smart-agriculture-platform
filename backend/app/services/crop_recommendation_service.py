"""Application orchestration for the remote crop recommendation service."""

from __future__ import annotations

from app.ai_modules.crop_recommendation.client import CropRecommendationClient
from app.schemas.recommendation import CropRecommendationRequest, CropRecommendationResponse


class CropRecommendationService:
    """Forward validated API input to the ML service without changing its result."""

    def __init__(self, client: CropRecommendationClient) -> None:
        self.client = client

    async def recommend(self, payload: CropRecommendationRequest) -> CropRecommendationResponse:
        return await self.client.predict(payload.model_dump())


def create_crop_recommendation_service() -> CropRecommendationService:
    """Create the configured HTTP client; no connection is made until a request."""

    from app.core.config import get_settings

    settings = get_settings()
    return CropRecommendationService(CropRecommendationClient(settings.ML_CROP_RECOMMENDATION_URL))
