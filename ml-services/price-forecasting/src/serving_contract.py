"""Private-research M06 serving contract. No raw data or pickle at runtime."""
from datetime import date, timedelta
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

SeriesId = Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
Horizon = Literal[7,14,28]
Price = Annotated[float, Field(gt=0, allow_inf_nan=False)]
UNIT = 'INR/quintal'
PROVENANCE = 'DMI/AGMARKNET (https://data.gov.in/resource/variety-wise-daily-market-prices-data-commodity); Manas Khandelwal Kaggle v134 (https://www.kaggle.com/datasets/khandelwalmanas/daily-commodity-prices-india); Hugging Face mirror 62ad5b4 (https://huggingface.co/datasets/DHIVAKARNAIDUSUNKARI/mandi-india-daily-prices-2001-2026); upstream declared GODL-India (https://data.gov.in/Godl). Adapted weekly medians; no endorsement.'
LIMITATION = 'Private historical research only; weekly median of reported daily modal prices, not live prices, transaction-weighted prices or sale guarantees. Direct government record parity and public/commercial rights remain unverified.'

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid')

class Series(Strict):
    series_id: SeriesId
    state: str
    district: str
    market: str
    commodity: str
    commodity_code: str
    variety: str
    grade: str

class Point(Strict):
    week: date
    price: Price
    reporting_days: int = Field(ge=3,le=7,strict=True)

class HistorySeries(Series):
    points: list[Point]

class HistoryArtifact(Strict):
    source_cutoff: date
    series: list[HistorySeries]

    @model_validator(mode='after')
    def check(self):
        ids=[s.series_id for s in self.series]
        if len(ids)!=len(set(ids)) or not ids: raise ValueError('Invalid series inventory')
        for s in self.series:
            weeks=[p.week for p in s.points]
            if not weeks or weeks!=sorted(set(weeks)) or any(w>self.source_cutoff or w.weekday()!=6 for w in weeks):
                raise ValueError('Invalid history chronology')
        return self

class ForecastRequest(Strict):
    series_id: SeriesId
    horizon_days: Horizon
    @model_validator(mode='before')
    @classmethod
    def strict_horizon(cls,v):
        if isinstance(v,dict) and type(v.get('horizon_days')) is not int: raise ValueError('Integer horizon required')
        return v

class Forecast(Strict):
    series_id: SeriesId
    horizon_days: Horizon
    origin: date
    target_week: date
    last_observation_week: date
    forecast_price: Price
    candidate: str

    @model_validator(mode='after')
    def chronology(self):
        if self.target_week-self.origin!=timedelta(days=self.horizon_days) or self.last_observation_week!=self.origin-timedelta(days=7) or self.origin.weekday()!=6:
            raise ValueError('Forecast chronology mismatch')
        return self

class ForecastArtifact(Strict):
    model_version: Literal['2.0.0-research']
    status: Literal['qualified_private_historical_snapshot']
    selection_sha256: SeriesId
    holdout_sha256: SeriesId
    source_cutoff: date
    forecasts: list[Forecast]
    @model_validator(mode='after')
    def inventory(self):
        keys=[(f.series_id,f.horizon_days) for f in self.forecasts]
        if not keys or len(keys)!=len(set(keys)) or any(f.last_observation_week!=self.source_cutoff for f in self.forecasts):
            raise ValueError('Invalid forecast inventory')
        return self

class Metadata(Strict):
    forecast_status: Literal['unavailable','qualified_private_historical_snapshot']
    history_available: bool
    history_cutoff: date | None
    forecast_cutoff: date | None
    model_version: str | None
    unit: Literal['INR/quintal']
    provenance: str
    limitations: str
    horizons: list[Horizon]

class Support(Strict):
    series: list[Series]
    forecast_support: dict[SeriesId,list[Horizon]]

class History(Strict):
    series_id: SeriesId
    unit: Literal['INR/quintal']
    source_cutoff: date
    points: list[Point]

class ForecastResponse(Forecast):
    unit: Literal['INR/quintal']
    model_version: Literal['2.0.0-research']
    provenance: str
    limitations: str
    prediction_interval: None = None
