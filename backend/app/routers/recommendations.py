"""Application endpoint delegating crop inference to the ML service."""

from __future__ import annotations

import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.ai_modules.crop_recommendation.client import MLServiceBadResponseError, MLServiceUnavailableError
from app.core.dependencies import DbSession, RequireFarmer
from app.routers.rate_limits import limit_predictions
from app.schemas.recommendation import CropRecommendationRequest, CropRecommendationResponse
from app.services.crop_recommendation_service import CropRecommendationService, create_crop_recommendation_service
from app.services.prediction_history import CROP_RECOMMENDATION, PredictionLink, check_link, record_prediction


LOGGER = logging.getLogger(__name__)
router = APIRouter()


def get_recommendation_service() -> CropRecommendationService:
    return create_crop_recommendation_service()


RecommendationService = Annotated[CropRecommendationService, Depends(get_recommendation_service)]


@router.post("", dependencies=[Depends(limit_predictions)], response_model=CropRecommendationResponse, summary="Get a crop recommendation")
async def recommend_crop(
    payload: CropRecommendationRequest,
    _farmer: RequireFarmer,
    service: RecommendationService,
    db: DbSession,
    response: Response,
    field_id: uuid.UUID | None = None,
    crop_cycle_id: uuid.UUID | None = None,
) -> CropRecommendationResponse:
    """Delegate a validated request to the remote model service with controlled failures."""

    link = PredictionLink(field_id, crop_cycle_id)
    await check_link(db, _farmer, link)
    try:
        result = await service.recommend(payload)
    except MLServiceUnavailableError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Crop recommendation service is unavailable") from error
    except MLServiceBadResponseError as error:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Crop recommendation service returned an invalid response") from error
    except Exception:
        LOGGER.exception("Crop recommendation request failed")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Crop recommendation service returned an invalid response") from None
    await record_prediction(db, _farmer, link, CROP_RECOMMENDATION, payload, result, response)
    return result
