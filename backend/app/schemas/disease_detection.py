"""Strict contract for the qualified M03 service and minimal history snapshot."""
import base64
import io
import uuid
from typing import Literal

from PIL import Image
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.ai_modules.disease_detection.class_contract import CLASSES

VERSION = '1.0.0-candidate'
LIMITATIONS = ['Not field-validated', 'Not calibrated', 'Only 38 supported crop/disease combinations', 'No real-world diagnosis guarantee']


class DiseaseContext(BaseModel):
    model_config = ConfigDict(extra='forbid')
    field_id: uuid.UUID | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)

    @model_validator(mode='after')
    def pair(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError('Latitude and longitude go together')
        return self


class ImageSnapshot(DiseaseContext):
    image_format: Literal['JPEG', 'PNG', 'WEBP']
    width: int
    height: int
    byte_size: int


class Label(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    class_index: int = Field(ge=0, le=37)
    class_label: str
    crop: str
    disease: str
    healthy: bool
    confidence: float = Field(ge=0, le=1, allow_inf_nan=False)

    @model_validator(mode='after')
    def known_class(self):
        if (self.class_label, self.crop, self.disease, self.healthy) != CLASSES[self.class_index]:
            raise ValueError('Class does not match qualified mapping')
        return self


class GradCAM(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    media_type: Literal['image/png']
    width: Literal[128]
    height: Literal[128]
    encoding: Literal['base64']
    data: str = Field(max_length=96_000)
    description: Literal['Relative model attention; not lesion localization or diagnosis.']

    @model_validator(mode='after')
    def image(self):
        try:
            with Image.open(io.BytesIO(base64.b64decode(self.data, validate=True)), formats=["PNG"]) as im:
                if im.format != 'PNG' or im.size != (128,128) or im.mode != 'L' or getattr(im,'n_frames',1) != 1:
                    raise ValueError('Invalid explanation')
                im.verify()
        except Exception:
            raise ValueError('Invalid explanation') from None
        return self


class DiseaseResponse(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    model_version: Literal['1.0.0-candidate']
    prediction: Label
    top_k: list[Label] = Field(min_length=3, max_length=3)
    confidence_calibrated: Literal[False]
    limitations: list[str] = Field(min_length=4, max_length=4)
    gradcam: GradCAM | None

    @model_validator(mode='after')
    def ranking(self):
        scores = [p.confidence for p in self.top_k]
        if self.prediction != self.top_k[0] or len({p.class_index for p in self.top_k}) != 3 or scores != sorted(scores, reverse=True) or sum(scores) > 1.00001 or self.limitations != LIMITATIONS:
            raise ValueError('Invalid prediction contract')
        return self


class DiseaseHistoryResult(BaseModel):
    model_version: str
    prediction: Label
    top_k: list[Label]
    confidence: float
    confidence_calibrated: Literal[False]
    limitations: list[str]
