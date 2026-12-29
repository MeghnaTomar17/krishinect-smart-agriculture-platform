"""Weather provider adapter. Open-Meteo is opt-in; no network by default."""

from datetime import datetime, timezone
from typing import Any, Protocol
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import httpx
from pydantic import ValidationError

from app.core.config import get_settings
from app.schemas.weather import WeatherRead


class WeatherProviderError(Exception):
    """Provider failed or returned invalid/unusable data."""


class WeatherProvider(Protocol):
    name: str

    async def fetch(self, latitude: float, longitude: float, days: int) -> dict[str, Any]: ...


class DisabledWeatherProvider:
    name = "unavailable"

    async def fetch(self, latitude: float, longitude: float, days: int) -> dict[str, Any]:
        raise WeatherProviderError("Weather provider is not configured")


class OpenMeteoProvider:
    name = "Open-Meteo"
    attribution = "Weather data by Open-Meteo (https://open-meteo.com/), CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/); converted and summarised by KrishiNect"
    endpoint = "https://api.open-meteo.com/v1/forecast"

    def __init__(self, timeout: float, client: httpx.AsyncClient | None = None):
        self.timeout = timeout
        self.client = client

    async def fetch(self, latitude: float, longitude: float, days: int) -> dict[str, Any]:
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max",
            "forecast_days": days,
            "timezone": "auto",
            "temperature_unit": "celsius",
            "wind_speed_unit": "kmh",
            "precipitation_unit": "mm",
        }
        async def request(client: httpx.AsyncClient) -> dict[str, Any]:
            # A single retry for transient failures; both attempts share the service's
            # outer deadline. Never retry quota errors or invalid requests.
            for attempt in range(2):
                try:
                    response = await client.get(self.endpoint, params=params, timeout=self.timeout / 2)
                    response.raise_for_status()
                    return response.json()
                except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                    transient = isinstance(exc, httpx.TransportError) or exc.response.status_code in (502, 503, 504)
                    if attempt or not transient:
                        raise WeatherProviderError("Weather provider request failed") from exc
                except ValueError as exc:
                    raise WeatherProviderError("Weather provider response was invalid") from exc
            raise WeatherProviderError("Weather provider request failed")

        if self.client:
            return await request(self.client)
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            return await request(client)


def configured_weather_provider() -> WeatherProvider:
    settings = get_settings()
    if settings.WEATHER_PROVIDER == "open_meteo":
        return OpenMeteoProvider(settings.WEATHER_PROVIDER_TIMEOUT_SECONDS)
    return DisabledWeatherProvider()


def parse_weather(payload: dict[str, Any], provider: WeatherProvider, latitude: float, longitude: float, days: int) -> dict[str, Any]:
    """Convert provider units/shape into the stable public response model."""
    try:
        current = payload["current"]
        daily = payload["daily"]
        units = payload["current_units"]
        if not all(isinstance(item, dict) for item in (current, daily, units)):
            raise ValueError("Unexpected provider object shape")
        if units.get("temperature_2m") != "°C" or units.get("wind_speed_10m") != "km/h":
            raise ValueError("Unexpected provider units")
        points = []
        for i, day in enumerate(daily["time"][:days]):
            points.append({
                "date": day,
                "min_temperature_c": daily["temperature_2m_min"][i],
                "max_temperature_c": daily["temperature_2m_max"][i],
                "precipitation_mm": daily["precipitation_sum"][i],
                "precipitation_probability_percent": daily.get("precipitation_probability_max", [None] * days)[i],
                "max_wind_speed_kmh": daily["wind_speed_10m_max"][i],
                "weather_code": daily["weather_code"][i],
            })
        if not points:
            raise ValueError("Forecast is empty")
        value = {
            "latitude": payload.get("latitude", latitude),
            "longitude": payload.get("longitude", longitude),
            "timezone": payload["timezone"],
            "provider": provider.name,
            "attribution": getattr(provider, "attribution", provider.name),
            "fetched_at": datetime.now(timezone.utc),
            "is_stale": False,
            "current": {
                "temperature_c": current["temperature_2m"],
                "feels_like_c": current["apparent_temperature"],
                "relative_humidity_percent": current["relative_humidity_2m"],
                "precipitation_mm": current["precipitation"],
                "weather_code": current["weather_code"],
                "wind_speed_kmh": current["wind_speed_10m"],
                "observed_at": datetime.fromisoformat(current["time"]).replace(tzinfo=ZoneInfo(payload["timezone"])) if datetime.fromisoformat(current["time"]).tzinfo is None else datetime.fromisoformat(current["time"]),
            },
            "forecast": points,
        }
        WeatherRead.model_validate(value)
        return value
    except (KeyError, IndexError, TypeError, ValueError, ValidationError, ZoneInfoNotFoundError) as exc:
        raise WeatherProviderError("Weather provider response was invalid") from exc
