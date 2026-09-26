"""HTTP request and response schemas for inference only."""

from math import isfinite

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PredictionRequest(BaseModel):
    """Exact raw nine-feature contract used by the packaged pipeline."""

    model_config = ConfigDict(extra="forbid")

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
    def numerical_values_must_be_finite(cls, value: float) -> float:
        if not isfinite(value):
            raise ValueError("must be a finite numeric value")
        return value


class PredictionResponse(BaseModel):
    predicted_fertilizer: str
    confidence: float = Field(ge=0.0, le=1.0)
    model_version: str
    confidence_note: str = "Model confidence score; not a calibrated real-world probability."


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool


class ModelInfoResponse(BaseModel):
    model_type: str
    number_of_classes: int
    expected_input_feature_count: int
    model_configuration: dict[str, object]
    package_version: str
