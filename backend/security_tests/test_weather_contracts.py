"""Provider contract validation without network or database access."""

import pytest

import app.services.weather_service as weather_service_module
from app.core.config import Settings
from app.services.weather_provider import DisabledWeatherProvider, WeatherProviderError, parse_weather
from app.services.weather_service import MemoryWeatherCache
from security_tests.async_helpers import run_immediate


class Provider:
    name = "test-provider"
    attribution = "Test provider"


def payload():
    return {
        "latitude": 18.5,
        "longitude": 73.8,
        "timezone": "Asia/Kolkata",
        "current_units": {"temperature_2m": "°C", "wind_speed_10m": "km/h"},
        "current": {
            "temperature_2m": 31.0,
            "apparent_temperature": 34.0,
            "relative_humidity_2m": 55,
            "precipitation": 0.0,
            "weather_code": 1,
            "wind_speed_10m": 8.5,
            "time": "2026-11-13T14:00",
        },
        "daily": {
            "time": ["2026-11-13"],
            "temperature_2m_min": [19.0],
            "temperature_2m_max": [32.0],
            "precipitation_sum": [0.0],
            "precipitation_probability_max": [10],
            "wind_speed_10m_max": [15.0],
            "weather_code": [1],
        },
    }


def test_weather_parser_maps_provider_units_and_attribution():
    result = parse_weather(payload(), Provider(), 18.5, 73.8, 7)

    assert result["current"]["temperature_c"] == 31.0
    assert result["forecast"][0]["precipitation_probability_percent"] == 10
    assert result["attribution"] == "Test provider"
    assert result["is_stale"] is False


def test_weather_parser_rejects_missing_provider_fields():
    broken = payload()
    del broken["daily"]["wind_speed_10m_max"]

    with pytest.raises(WeatherProviderError):
        parse_weather(broken, Provider(), 18.5, 73.8, 7)


def test_weather_parser_rejects_unexpected_units():
    broken = payload()
    broken["current_units"]["temperature_2m"] = "°F"

    with pytest.raises(WeatherProviderError):
        parse_weather(broken, Provider(), 18.5, 73.8, 7)


def test_weather_provider_defaults_disabled_and_makes_no_network_request():
    settings = Settings(_env_file=None, JWT_SECRET_KEY="test-only-secret-that-is-at-least-32-chars")
    assert settings.WEATHER_PROVIDER == "disabled"
    with pytest.raises(WeatherProviderError, match="not configured"):
        run_immediate(DisabledWeatherProvider().fetch(18.5, 73.8, 7))


def test_weather_cache_returns_fresh_then_bounded_stale_then_expires(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(weather_service_module.time, "monotonic", lambda: clock[0])
    cache = MemoryWeatherCache()
    key = (18.5, 73.8, 7)
    observation = {"source": "provider-backed"}

    run_immediate(cache.set(key, observation, ttl=10, stale_ttl=5))
    assert run_immediate(cache.get(key)) == (observation, False)
    clock[0] = 111.0
    assert run_immediate(cache.get(key)) == (observation, True)
    clock[0] = 115.0
    assert run_immediate(cache.get(key)) == (None, False)
