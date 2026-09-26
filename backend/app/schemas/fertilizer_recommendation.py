"""Backend contracts for fertilizer recommendation orchestration."""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict, Field, field_validator


class FertilizerRecommendationRequest(BaseModel):
    """Exact finite nine-field request forwarded to the external service."""

    model_config = ConfigDict(extra="forbid", strict=True)

    District_Name: str = Field(min_length=1)
    Soil_color: str = Field(min_length=1)
    Crop: str = Field(min_length=1)
    Nitrogen: float
    Phosphorus: float
    Potassium: float
    pH: float
    Rainfall: float
    Temperature: float

    @field_validator("Nitrogen", "Phosphorus", "Potassium", "pH", "Rainfall", "Temperature")
    @classmethod
    def require_finite(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("must be a finite number")
        return value


class FertilizerRecommendationResponse(BaseModel):
    predicted_fertilizer: str
    confidence: float = Field(ge=0, le=1)
    model_version: str
