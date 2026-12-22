from datetime import datetime

import pytest
from key_value.aio.stores.memory import MemoryStore
from key_value.aio.stores.null import NullStore

from mcp_weather.config import AppConfig, CacheConfig
from mcp_weather.geocoding_service import GeocodingService
from mcp_weather.location_data import LocationData
from mcp_weather.server import WeatherMCPService


def test_create_cache_returns_memory_store_for_memory_backend() -> None:
    service = WeatherMCPService(AppConfig(cache=CacheConfig(backend="memory")))

    assert isinstance(service._create_cache(), MemoryStore)


def test_create_cache_returns_null_store_for_none_backend() -> None:
    service = WeatherMCPService(AppConfig(cache=CacheConfig(backend="none")))

    assert isinstance(service._create_cache(), NullStore)


@pytest.mark.parametrize("backend", ["memory", "none"])
def test_cache_backend_env_overrides_default(monkeypatch, backend: str) -> None:
    monkeypatch.setenv("WEATHER_CACHE_BACKEND", backend)

    assert AppConfig().cache.backend == backend


def test_location_data_round_trip() -> None:
    created_at = datetime(2024, 1, 2, 3, 4, 5)
    location = LocationData(
        latitude=48.85,
        longitude=2.35,
        name="Paris",
        country="France",
        timezone="Europe/Paris",
        cached_at=created_at,
    )

    data = location.to_dict()
    restored = LocationData.from_dict(data)

    assert data["cached_at"] == created_at.isoformat()
    assert restored.latitude == 48.85
    assert restored.longitude == 2.35
    assert restored.name == "Paris"
    assert restored.country == "France"
    assert restored.timezone == "Europe/Paris"
    assert restored.cached_at == created_at


def test_location_data_from_legacy_dict_without_cached_at() -> None:
    restored = LocationData.from_dict({"latitude": 48.85, "longitude": 2.35, "name": "Paris"})

    assert restored.country == ""
    assert restored.timezone == "auto"
    assert isinstance(restored.cached_at, datetime)


@pytest.mark.parametrize(("backend", "expected_calls"), [("memory", 1), ("none", 2)])
async def test_geocoding_cache_hit_and_miss(
    monkeypatch: pytest.MonkeyPatch, backend: str, expected_calls: int
) -> None:
    store = MemoryStore() if backend == "memory" else NullStore()
    service = GeocodingService("https://example.invalid/search", store)
    calls: list[str] = []

    async def fake_geocode(session: object, location: str) -> LocationData:
        calls.append(location)
        return LocationData(
            latitude=48.85,
            longitude=2.35,
            name="Paris",
            country="France",
            timezone="Europe/Paris",
        )

    monkeypatch.setattr(service, "geocode_location", fake_geocode)

    first = await service.get_location_coordinates(object(), "Paris")  # type: ignore[arg-type]
    second = await service.get_location_coordinates(object(), "paris")  # type: ignore[arg-type]

    assert first.latitude == 48.85
    assert second.name == "Paris"
    assert len(calls) == expected_calls
