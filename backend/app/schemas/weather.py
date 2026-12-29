"""Validated, provider-neutral weather response contracts."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class CurrentWeather(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    temperature_c: float
    feels_like_c: float
    relative_humidity_percent: int = Field(ge=0, le=100)
    precipitation_mm: float = Field(ge=0)
    weather_code: int
    wind_speed_kmh: float = Field(ge=0)
    observed_at: datetime


class ForecastDay(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    date: date
    min_temperature_c: float
    max_temperature_c: float
    precipitation_mm: float = Field(ge=0)
    precipitation_probability_percent: int | None = Field(default=None, ge=0, le=100)
    max_wind_speed_kmh: float = Field(ge=0)
    weather_code: int


class WeatherAdvisory(BaseModel):
    """A fixed threshold applied to one forecast day. Informational only."""

    date: date
    code: str
    message: str
    basis: str


class WeatherRead(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    timezone: str
    provider: str
    attribution: str
    fetched_at: datetime
    is_stale: bool
    current: CurrentWeather
    forecast: list[ForecastDay]
    advisories: list[WeatherAdvisory] = []
