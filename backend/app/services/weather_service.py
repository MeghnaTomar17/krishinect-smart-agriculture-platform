"""Weather caching and stale-on-provider-failure behavior."""

import asyncio
import time
from typing import Any, Protocol

from fastapi import HTTPException

from app.core.config import get_settings
from app.schemas.weather import ForecastDay, WeatherAdvisory, WeatherRead
from app.services.weather_provider import WeatherProvider, WeatherProviderError, parse_weather


class WeatherCache(Protocol):
    async def get(self, key: tuple[float, float, int]) -> tuple[dict[str, Any] | None, bool]: ...

    async def set(self, key: tuple[float, float, int], value: dict[str, Any], ttl: int, stale_ttl: int) -> None: ...


HEAVY_RAIN_MM = 10.0
LIKELY_RAIN_PERCENT = 70
HOT_DAY_C = 40.0
STRONG_WIND_KMH = 30.0


def forecast_advisories(days: list[ForecastDay]) -> list[WeatherAdvisory]:
    """Apply documented thresholds to provider values. No dosage or irrigation advice."""

    notes = []
    for day in days:
        chance = day.precipitation_probability_percent
        if day.precipitation_mm >= HEAVY_RAIN_MM or (chance is not None and chance >= LIKELY_RAIN_PERCENT):
            notes.append(WeatherAdvisory(
                date=day.date, code="rain",
                message="Rain may disrupt outdoor work such as spraying or harvesting.",
                basis=f"{day.precipitation_mm} mm forecast (threshold {HEAVY_RAIN_MM} mm or {LIKELY_RAIN_PERCENT}% chance)",
            ))
        if day.max_temperature_c >= HOT_DAY_C:
            notes.append(WeatherAdvisory(
                date=day.date, code="heat",
                message="Very hot day. Plan field work for cooler hours.",
                basis=f"{day.max_temperature_c} C maximum (threshold {HOT_DAY_C} C)",
            ))
        if day.max_wind_speed_kmh >= STRONG_WIND_KMH:
            notes.append(WeatherAdvisory(
                date=day.date, code="wind",
                message="Strong wind can cause spray drift.",
                basis=f"{day.max_wind_speed_kmh} km/h maximum (threshold {STRONG_WIND_KMH} km/h)",
            ))
    return notes


def _with_advisories(value: dict[str, Any]) -> WeatherRead:
    weather = WeatherRead(**value)
    weather.advisories = forecast_advisories(weather.forecast)
    return weather


class MemoryWeatherCache:
    def __init__(self, max_entries: int = 2048) -> None:
        self._values: dict[tuple[float, float, int], tuple[float, float, dict[str, Any]]] = {}
        self._lock = asyncio.Lock()
        self._max_entries = max(1, max_entries)

    async def get(self, key: tuple[float, float, int]) -> tuple[dict[str, Any] | None, bool]:
        async with self._lock:
            item = self._values.get(key)
            if item is None:
                return None, False
            fresh_until, stale_until, value = item
            now = time.monotonic()
            if now >= stale_until:
                self._values.pop(key, None)
                return None, False
            return value, now >= fresh_until

    async def set(self, key: tuple[float, float, int], value: dict[str, Any], ttl: int, stale_ttl: int) -> None:
        async with self._lock:
            now = time.monotonic()
            if key not in self._values and len(self._values) >= self._max_entries:
                oldest = min(self._values, key=lambda entry: self._values[entry][1])
                del self._values[oldest]
            self._values[key] = (now + ttl, now + ttl + stale_ttl, value)


class WeatherService:
    def __init__(self, provider: WeatherProvider, cache: WeatherCache | None = None):
        self.provider = provider
        self.cache = cache or weather_cache

    async def get(self, latitude: float, longitude: float, days: int) -> WeatherRead:
        settings = get_settings()
        if days > settings.WEATHER_FORECAST_DAYS:
            raise HTTPException(status_code=422, detail="Forecast horizon exceeds configured limit")
        key = (round(latitude, 4), round(longitude, 4), days)
        cached, stale = await self.cache.get(key)
        if cached is not None and not stale:
            return _with_advisories(cached)
        try:
            payload = await asyncio.wait_for(
                self.provider.fetch(latitude, longitude, days),
                timeout=settings.WEATHER_PROVIDER_TIMEOUT_SECONDS + 1,
            )
            value = parse_weather(payload, self.provider, latitude, longitude, days)
            await self.cache.set(key, value, settings.WEATHER_CACHE_TTL_SECONDS, settings.WEATHER_STALE_TTL_SECONDS)
            return _with_advisories(value)
        except (WeatherProviderError, asyncio.TimeoutError):
            if cached:
                cached = {**cached, "is_stale": stale}
                return _with_advisories(cached)
            raise HTTPException(status_code=503, detail="Weather data is currently unavailable") from None


weather_cache = MemoryWeatherCache()
