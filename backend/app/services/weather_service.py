"""Weather caching and stale-on-provider-failure behavior."""

import asyncio
import time
from typing import Any, Protocol

from fastapi import HTTPException

from app.core.config import get_settings
from app.schemas.weather import WeatherRead
from app.services.weather_provider import WeatherProvider, WeatherProviderError, parse_weather


class WeatherCache(Protocol):
    async def get(self, key: tuple[float, float, int]) -> tuple[dict[str, Any] | None, bool]: ...

    async def set(self, key: tuple[float, float, int], value: dict[str, Any], ttl: int, stale_ttl: int) -> None: ...


class MemoryWeatherCache:
    def __init__(self) -> None:
        self._values: dict[tuple[float, float, int], tuple[float, float, dict[str, Any]]] = {}
        self._lock = asyncio.Lock()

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
        try:
            payload = await asyncio.wait_for(
                self.provider.fetch(latitude, longitude, days),
                timeout=settings.WEATHER_PROVIDER_TIMEOUT_SECONDS + 1,
            )
            value = parse_weather(payload, self.provider, latitude, longitude, days)
            await self.cache.set(key, value, settings.WEATHER_CACHE_TTL_SECONDS, settings.WEATHER_STALE_TTL_SECONDS)
            return WeatherRead(**value)
        except (WeatherProviderError, asyncio.TimeoutError):
            if cached:
                cached = {**cached, "is_stale": stale}
                return WeatherRead(**cached)
            raise HTTPException(status_code=503, detail="Weather data is currently unavailable") from None


weather_cache = MemoryWeatherCache()
