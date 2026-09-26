"""FastAPI application for verified fertilizer-model inference."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request

from app.config import INPUT_SCHEMA_PATH, MODEL_ARTIFACT_PATH, MODEL_METADATA_PATH
from app.model_service import FertilizerModelService, ModelIntegrityError
from app.schemas import HealthResponse, ModelInfoResponse, PredictionRequest, PredictionResponse


@asynccontextmanager
async def lifespan(application: FastAPI):
    service = FertilizerModelService(MODEL_ARTIFACT_PATH, MODEL_METADATA_PATH, INPUT_SCHEMA_PATH)
    try:
        service.load()
    except (ModelIntegrityError, OSError, ValueError, KeyError) as error:
        raise RuntimeError("Fertilizer inference service could not load the verified deployment artifact.") from error
    application.state.model_service = service
    yield


app = FastAPI(
    title="Fertilizer Recommendation Inference API",
    version="1.0.0",
    description="Inference-only API backed by the checksum-verified finalized pipeline.",
    lifespan=lifespan,
)


def get_service(request: Request) -> FertilizerModelService:
    service = getattr(request.app.state, "model_service", None)
    if service is None or not service.loaded:
        raise HTTPException(status_code=503, detail="Finalized model is unavailable.")
    return service


@app.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    service = getattr(request.app.state, "model_service", None)
    return HealthResponse(status="healthy" if service and service.loaded else "unhealthy", model_loaded=bool(service and service.loaded))


@app.get("/model-info", response_model=ModelInfoResponse)
def model_info(request: Request) -> ModelInfoResponse:
    service = get_service(request)
    try:
        return ModelInfoResponse(**service.model_info())
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail="Finalized model is unavailable.") from error


@app.post("/predict", response_model=PredictionResponse)
def predict(payload: PredictionRequest, request: Request) -> PredictionResponse:
    service = get_service(request)
    try:
        fertilizer, confidence = service.predict(payload)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail="Finalized model is unavailable.") from error
    except Exception as error:
        raise HTTPException(status_code=500, detail="Prediction failed.") from error
    return PredictionResponse(predicted_fertilizer=fertilizer, confidence=confidence, model_version="1.0.0")
