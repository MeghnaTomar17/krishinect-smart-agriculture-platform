"""Application endpoint delegating fertilizer inference to the ML service."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.ai_modules.fertilizer_recommendation.client import (
    FertilizerMLServiceBadResponseError,
    FertilizerMLServiceInputError,
    FertilizerMLServiceUnavailableError,
)
from app.core.dependencies import RequireFarmer
from app.schemas.fertilizer_recommendation import FertilizerRecommendationRequest, FertilizerRecommendationResponse
from app.services.fertilizer_recommendation_service import FertilizerRecommendationService, create_fertilizer_recommendation_service


LOGGER = logging.getLogger(__name__)
router = APIRouter()


def get_fertilizer_recommendation_service() -> FertilizerRecommendationService:
    return create_fertilizer_recommendation_service()


FertilizerRecommendationDependency = Annotated[FertilizerRecommendationService, Depends(get_fertilizer_recommendation_service)]


@router.post("", response_model=FertilizerRecommendationResponse, summary="Get a fertilizer recommendation")
async def recommend_fertilizer(
    payload: FertilizerRecommendationRequest,
    _farmer: RequireFarmer,
    service: FertilizerRecommendationDependency,
) -> FertilizerRecommendationResponse:
    """Delegate a validated request while preserving explicit upstream failure semantics."""

    try:
        return await service.recommend(payload)
    except FertilizerMLServiceInputError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Fertilizer recommendation input is not supported") from error
    except FertilizerMLServiceUnavailableError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Fertilizer recommendation service is unavailable") from error
    except FertilizerMLServiceBadResponseError as error:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Fertilizer recommendation service returned an invalid response") from error
    except Exception:
        LOGGER.exception("Fertilizer recommendation request failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Fertilizer recommendation could not be completed") from None
