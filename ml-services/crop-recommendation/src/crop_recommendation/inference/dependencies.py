"""FastAPI dependency helpers kept separate from the service implementation."""

from __future__ import annotations

from fastapi import Request

from .service import CropRecommendationService


def get_inference_service(request: Request) -> CropRecommendationService:
    return request.app.state.inference_service
