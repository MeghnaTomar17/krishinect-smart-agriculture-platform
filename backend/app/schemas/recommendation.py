"""Backend API contracts for crop recommendation orchestration."""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CropRecommendationRequest(BaseModel):
    """Seven finite numerical inputs forwarded unchanged to the ML service."""

    model_config = ConfigDict(extra="forbid", strict=True)

    N: float
    P: float
    K: float
    temperature: float
    humidity: float
    ph: float
    rainfall: float

    @field_validator("N", "P", "K", "temperature", "humidity", "ph", "rainfall")
    @classmethod
    def require_finite(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("must be a finite number")
        return value


class TopCropPrediction(BaseModel):
    crop: str
    probability: float = Field(ge=0, le=1)


class CropRecommendationResponse(BaseModel):
    crop: str
    confidence: float = Field(ge=0, le=1)
    top_predictions: list[TopCropPrediction] = Field(min_length=3, max_length=3)
    model_version: str
