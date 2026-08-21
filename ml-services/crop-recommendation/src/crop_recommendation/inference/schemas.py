"""HTTP-independent request and response schemas for inference."""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CropRecommendationRequest(BaseModel):
    """Exactly the seven finite numerical features expected by the artifact."""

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
    def finite_number(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("must be a finite number")
        return value


class TopPrediction(BaseModel):
    crop: str
    probability: float = Field(ge=0, le=1)


class CropRecommendationResponse(BaseModel):
    crop: str
    confidence: float = Field(ge=0, le=1)
    top_predictions: list[TopPrediction] = Field(min_length=3, max_length=3)
    model_version: str


class HealthResponse(BaseModel):
    status: str


class ReadinessResponse(HealthResponse):
    model_version: str
