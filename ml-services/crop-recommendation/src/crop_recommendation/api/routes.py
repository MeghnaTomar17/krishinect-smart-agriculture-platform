"""Thin HTTP routes for crop model health and predictions."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, status

from crop_recommendation.inference.dependencies import get_inference_service
from crop_recommendation.inference.schemas import CropRecommendationRequest, CropRecommendationResponse, HealthResponse, ReadinessResponse
from crop_recommendation.inference.service import CropRecommendationService, ServiceNotReadyError


LOGGER = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health", response_model=HealthResponse, summary="Process liveness")
def health() -> HealthResponse:
    """Return process liveness without loading or invoking the model."""

    return HealthResponse(status="ok")


@router.get("/health/ready", response_model=ReadinessResponse, summary="Model readiness")
def readiness(service: CropRecommendationService = Depends(get_inference_service)) -> ReadinessResponse:
    """Return ready only after artifact validation and loading succeeded."""

    if not service.is_ready or service.model_version is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Model service is not ready")
    return ReadinessResponse(status="ready", model_version=service.model_version)


@router.post("/predict", response_model=CropRecommendationResponse, summary="Recommend a crop")
def predict(request: CropRecommendationRequest, service: CropRecommendationService = Depends(get_inference_service)) -> CropRecommendationResponse:
    """Return the model prediction and top three probability-ranked crops."""

    try:
        return service.predict(request)
    except ServiceNotReadyError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Model service is not ready") from error
    except Exception:
        LOGGER.exception("Crop prediction failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Prediction could not be completed") from None
