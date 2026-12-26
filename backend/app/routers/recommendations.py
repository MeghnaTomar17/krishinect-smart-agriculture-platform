"""Application endpoint delegating crop inference to the ML service."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.ai_modules.crop_recommendation.client import MLServiceBadResponseError, MLServiceUnavailableError
from app.core.dependencies import RequireFarmer
from app.schemas.recommendation import CropRecommendationRequest, CropRecommendationResponse
from app.services.crop_recommendation_service import CropRecommendationService, create_crop_recommendation_service


LOGGER = logging.getLogger(__name__)
router = APIRouter()


def get_recommendation_service() -> CropRecommendationService:
    return create_crop_recommendation_service()


RecommendationService = Annotated[CropRecommendationService, Depends(get_recommendation_service)]


@router.post("", response_model=CropRecommendationResponse, summary="Get a crop recommendation")
async def recommend_crop(payload: CropRecommendationRequest, _farmer: RequireFarmer, service: RecommendationService) -> CropRecommendationResponse:
    """Delegate a validated request to the remote model service with controlled failures."""

    try:
        return await service.recommend(payload)
    except MLServiceUnavailableError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Crop recommendation service is unavailable") from error
    except MLServiceBadResponseError as error:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Crop recommendation service returned an invalid response") from error
    except Exception:
        LOGGER.exception("Crop recommendation request failed")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Crop recommendation service returned an invalid response") from None
