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


def test_location_data_rejects_non_datetime_cached_at() -> None:
    with pytest.raises(TypeError, match="cached_at"):
        LocationData(
            latitude=48.85,
            longitude=2.35,
            name="Paris",
            cached_at="2024-01-02T03:04:05",  # type: ignore[arg-type]
        )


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


async def test_memory_cache_respects_configured_max_entries() -> None:
    config = AppConfig(cache=CacheConfig(backend="memory", max_entries=1))
    cache = WeatherMCPService(config)._create_cache()

    await cache.put("a", {"name": "A"})
    await cache.put("b", {"name": "B"})

    assert await cache.get("a") is None
    assert await cache.get("b") == {"name": "B"}


async def test_legacy_cache_dict_is_read_as_cache_hit(monkeypatch) -> None:
    store = MemoryStore()
    await store.put(
        "paris",
        {"latitude": 48.85, "longitude": 2.35, "name": "Paris"},
    )
    service = GeocodingService("https://example.invalid/search", store)

    async def fail_if_called(session: object, location: str) -> LocationData:
        raise AssertionError("cache hit should not call the geocoder")

    monkeypatch.setattr(service, "geocode_location", fail_if_called)

    result = await service.get_location_coordinates(object(), "Paris")  # type: ignore[arg-type]

    assert result.name == "Paris"
    assert result.latitude == 48.85
    assert result.cached_at is not None


def test_location_data_round_trip_preserves_country_code() -> None:
    location = LocationData(
        latitude=48.85,
        longitude=2.35,
        name="Paris",
        country="France",
        country_code=" fr ",
        timezone="Europe/Paris",
    )
    assert location.country_code == "FR"
    data = location.to_dict()
    assert data["country_code"] == "FR"
    restored = LocationData.from_dict(data)
    assert restored.country_code == "FR"


def test_location_data_normalizes_invalid_country_code_and_timezone() -> None:
    location = LocationData(
        latitude=48.85,
        longitude=2.35,
        name="Paris",
        country_code="not-a-code",
        timezone="Not/A_Zone",
    )
    assert location.country_code is None
    assert location.timezone == "auto"
    overlong = LocationData(
        latitude=48.85,
        longitude=2.35,
        name="Paris",
        timezone="B" * 300,
    )
    assert overlong.timezone == "auto"


async def test_geocoding_cache_bypass_does_not_read_or_write(monkeypatch) -> None:
    store = MemoryStore()
    service = GeocodingService("https://example.invalid/search", store)
    await store.put(
        "paris",
        LocationData(latitude=1.0, longitude=2.0, name="Cached", timezone="Europe/Paris").to_dict(),
    )
    calls: list[str] = []

    async def fake_geocode(session: object, label: str) -> LocationData:
        calls.append(label)
        return LocationData(
            latitude=48.85, longitude=2.35, name="Paris", country="France", timezone="Europe/Paris"
        )

    monkeypatch.setattr(service, "geocode_location", fake_geocode)

    first = await service.get_location_coordinates(object(), "Paris", use_cache=False)  # type: ignore[arg-type]
    second = await service.get_location_coordinates(object(), "Paris", use_cache=False)  # type: ignore[arg-type]

    assert first.name == "Paris" and second.name == "Paris"
    assert calls == ["Paris", "Paris"]
    assert (await store.get("paris"))["name"] == "Cached"


async def test_invalid_iana_cached_timezone_normalizes_to_auto(monkeypatch) -> None:
    store = MemoryStore()
    service = GeocodingService("https://example.invalid/search", store)
    await store.put(
        "paris",
        {
            "latitude": 48.85,
            "longitude": 2.35,
            "name": "Paris",
            "timezone": "Not/A_Zone",
        },
    )

    async def fail_geocode(session: object, location: str) -> LocationData:
        raise AssertionError("cache record with invalid IANA should be normalized, not evicted")

    monkeypatch.setattr(service, "geocode_location", fail_geocode)
    result = await service.get_location_coordinates(object(), "Paris")  # type: ignore[arg-type]
    assert result.name == "Paris"
    assert result.timezone == "auto"


async def test_overlong_cached_timezone_normalizes_to_auto(monkeypatch) -> None:
    store = MemoryStore()
    service = GeocodingService("https://example.invalid/search", store)
    await store.put(
        "paris",
        {
            "latitude": 48.85,
            "longitude": 2.35,
            "name": "Paris",
            "timezone": "A" * 300,
        },
    )

    async def fail_geocode(session: object, location: str) -> LocationData:
        raise AssertionError("overlong timezone should normalize, not evict")

    monkeypatch.setattr(service, "geocode_location", fail_geocode)
    result = await service.get_location_coordinates(object(), "Paris")  # type: ignore[arg-type]
    assert result.name == "Paris"
    assert result.timezone == "auto"
