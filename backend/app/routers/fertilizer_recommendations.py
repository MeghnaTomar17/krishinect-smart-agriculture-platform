"""Application endpoint delegating fertilizer inference to the ML service."""

from __future__ import annotations

import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.ai_modules.fertilizer_recommendation.client import (
    FertilizerMLServiceBadResponseError,
    FertilizerMLServiceInputError,
    FertilizerMLServiceUnavailableError,
)
from app.core.dependencies import DbSession, RequireFarmer
from app.routers.rate_limits import limit_predictions
from app.schemas.fertilizer_recommendation import FertilizerRecommendationRequest, FertilizerRecommendationResponse
from app.services.fertilizer_recommendation_service import FertilizerRecommendationService, create_fertilizer_recommendation_service
from app.services.prediction_history import FERTILIZER_RECOMMENDATION, PredictionLink, check_link, record_prediction


LOGGER = logging.getLogger(__name__)
router = APIRouter()


def get_fertilizer_recommendation_service() -> FertilizerRecommendationService:
    return create_fertilizer_recommendation_service()


FertilizerRecommendationDependency = Annotated[FertilizerRecommendationService, Depends(get_fertilizer_recommendation_service)]


@router.post("", dependencies=[Depends(limit_predictions)], response_model=FertilizerRecommendationResponse, summary="Get a fertilizer recommendation")
async def recommend_fertilizer(
    payload: FertilizerRecommendationRequest,
    _farmer: RequireFarmer,
    service: FertilizerRecommendationDependency,
    db: DbSession,
    response: Response,
    field_id: uuid.UUID | None = None,
    crop_cycle_id: uuid.UUID | None = None,
) -> FertilizerRecommendationResponse:
    """Delegate a validated request while preserving explicit upstream failure semantics."""

    link = PredictionLink(field_id, crop_cycle_id)
    await check_link(db, _farmer, link)
    try:
        result = await service.recommend(payload)
    except FertilizerMLServiceInputError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Fertilizer recommendation input is not supported") from error
    except FertilizerMLServiceUnavailableError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Fertilizer recommendation service is unavailable") from error
    except FertilizerMLServiceBadResponseError as error:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Fertilizer recommendation service returned an invalid response") from error
    except Exception:
        LOGGER.exception("Fertilizer recommendation request failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Fertilizer recommendation could not be completed") from None
    await record_prediction(db, _farmer, link, FERTILIZER_RECOMMENDATION, payload, result, response)
    return result
