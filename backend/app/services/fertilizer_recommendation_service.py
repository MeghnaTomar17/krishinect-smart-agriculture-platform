"""Application orchestration for the remote fertilizer recommendation service."""

from __future__ import annotations

from app.ai_modules.fertilizer_recommendation.client import FertilizerRecommendationClient
from app.schemas.fertilizer_recommendation import FertilizerRecommendationRequest, FertilizerRecommendationResponse


class FertilizerRecommendationService:
    """Forward validated application input unchanged to the remote service."""

    def __init__(self, client: FertilizerRecommendationClient) -> None:
        self.client = client

    async def recommend(self, payload: FertilizerRecommendationRequest) -> FertilizerRecommendationResponse:
        return await self.client.predict(payload.model_dump())


def create_fertilizer_recommendation_service() -> FertilizerRecommendationService:
    """Create the configured HTTP client without connecting until a request."""

    from app.core.config import get_settings

    settings = get_settings()
    return FertilizerRecommendationService(FertilizerRecommendationClient(settings.ML_FERTILIZER_RECOMMENDATION_URL))
