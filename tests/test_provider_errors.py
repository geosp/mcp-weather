import pytest
from aiohttp import ClientError
from fastmcp.exceptions import ToolError
from key_value.aio.stores.memory import MemoryStore
from key_value.aio.stores.null import NullStore
from pydantic import ValidationError

from mcp_weather.config import WeatherAPIConfig
from mcp_weather.geocoding_service import GeocodingService
from mcp_weather.location_data import LocationData
from mcp_weather.weather_service import WeatherService


class FakeResponse:
    def __init__(self, status: int = 200, text: str = "", payload: dict | None = None) -> None:
        self.status = status
        self._text = text
        self._payload = payload or {}

    async def text(self) -> str:
        return self._text

    async def json(self) -> dict:
        return self._payload


class FakeResponseContext:
    def __init__(self, response: FakeResponse) -> None:
        self._response = response

    async def __aenter__(self) -> FakeResponse:
        return self._response

    async def __aexit__(self, *args: object) -> bool:
        return False


class FakeSession:
    def __init__(self, response: FakeResponse | None = None, error: Exception | None = None):
        self._response = response
        self._error = error

    def get(self, *args: object, **kwargs: object) -> FakeResponseContext:
        if self._error is not None:
            raise self._error
        assert self._response is not None
        return FakeResponseContext(self._response)


def make_weather_service() -> WeatherService:
    return WeatherService(WeatherAPIConfig(), NullStore())


def make_geocoding_service() -> GeocodingService:
    return GeocodingService("https://example.invalid/search", NullStore())


async def test_weather_non_200_returns_fixed_tool_error_without_body() -> None:
    session = FakeSession(FakeResponse(status=502, text="SECRET_UPSTREAM_BODY"))

    with pytest.raises(ToolError) as excinfo:
        await make_weather_service()._fetch_weather(session, 30.0, -84.0)  # type: ignore[arg-type]

    assert excinfo.value.__cause__ is None
    assert str(excinfo.value) == "Weather service unavailable"
    assert "SECRET" not in str(excinfo.value)


@pytest.mark.parametrize("error", [ClientError("SECRET_NETWORK"), TimeoutError("SECRET_TIMEOUT")])
async def test_weather_provider_error_returns_fixed_tool_error_without_cause(
    error: Exception,
) -> None:
    session = FakeSession(error=error)

    with pytest.raises(ToolError) as excinfo:
        await make_weather_service()._fetch_weather(session, 30.0, -84.0)  # type: ignore[arg-type]

    assert excinfo.value.__cause__ is None
    assert str(excinfo.value) == "Weather service unavailable"


async def test_weather_unexpected_error_propagates() -> None:
    session = FakeSession(error=RuntimeError("SECRET_RUNTIME"))

    with pytest.raises(RuntimeError, match="SECRET_RUNTIME"):
        await make_weather_service()._fetch_weather(session, 30.0, -84.0)  # type: ignore[arg-type]


async def test_geocoding_non_200_returns_fixed_tool_error_without_body() -> None:
    session = FakeSession(FakeResponse(status=500, text="SECRET_UPSTREAM_BODY"))

    with pytest.raises(ToolError) as excinfo:
        await make_geocoding_service().geocode_location(session, "Nowhere")  # type: ignore[arg-type]

    assert excinfo.value.__cause__ is None
    assert str(excinfo.value) == "Geocoding service unavailable"
    assert "SECRET" not in str(excinfo.value)


async def test_geocoding_not_found_returns_fixed_tool_error_without_location() -> None:
    session = FakeSession(FakeResponse(status=200, payload={"results": []}))

    with pytest.raises(ToolError) as excinfo:
        await make_geocoding_service().geocode_location(session, "Secret Place")  # type: ignore[arg-type]

    assert excinfo.value.__cause__ is None
    assert str(excinfo.value) == "Location not found"
    assert "Secret Place" not in str(excinfo.value)


@pytest.mark.parametrize("error", [ClientError("SECRET_NETWORK"), TimeoutError("SECRET_TIMEOUT")])
async def test_geocoding_provider_error_returns_fixed_tool_error_without_cause(
    error: Exception,
) -> None:
    session = FakeSession(error=error)

    with pytest.raises(ToolError) as excinfo:
        await make_geocoding_service().geocode_location(session, "Nowhere")  # type: ignore[arg-type]

    assert excinfo.value.__cause__ is None
    assert str(excinfo.value) == "Geocoding service unavailable"


async def test_geocoding_unexpected_error_propagates() -> None:
    session = FakeSession(error=RuntimeError("SECRET_RUNTIME"))

    with pytest.raises(RuntimeError, match="SECRET_RUNTIME"):
        await make_geocoding_service().geocode_location(session, "Nowhere")  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "malformed",
    [
        {
            "latitude": None,
            "longitude": 2.0,
            "name": "Paris",
            "country": "France",
            "timezone": "Europe/Paris",
        },
        {
            "latitude": 48.85,
            "longitude": 2.35,
            "name": "Paris",
            "country": None,
            "timezone": "Europe/Paris",
        },
        {
            "latitude": 48.85,
            "longitude": 2.35,
            "name": None,
            "country": "France",
            "timezone": "Europe/Paris",
        },
        {
            "latitude": 48.85,
            "longitude": 2.35,
            "name": "Paris",
            "country": "France",
            "timezone": None,
        },
        {"latitude": 48.85, "longitude": 2.35, "country": "France", "timezone": "Europe/Paris"},
        {
            "latitude": True,
            "longitude": 2.35,
            "name": "Paris",
            "country": "France",
            "timezone": "Europe/Paris",
        },
        {
            "latitude": "NaN",
            "longitude": 2.35,
            "name": "Paris",
            "country": "France",
            "timezone": "Europe/Paris",
        },
        {},
    ],
)
async def test_malformed_cache_entry_is_evicted_and_regeocoded(
    monkeypatch, malformed: dict[str, object]
) -> None:
    store = MemoryStore()
    service = GeocodingService("https://example.invalid/search", store)
    await store.put("paris", malformed)
    calls: list[str] = []

    async def fake_geocode(session: object, location: str) -> LocationData:
        calls.append(location)
        return LocationData(
            latitude=48.8566,
            longitude=2.35,
            name="Paris",
            country="France",
            timezone="Europe/Paris",
        )

    monkeypatch.setattr(service, "geocode_location", fake_geocode)
    result = await service.get_location_coordinates(FakeSession(), "Paris")  # type: ignore[arg-type]

    assert calls == ["Paris"]
    assert result.latitude == 48.8566
    cached = await store.get("paris")
    assert cached is not None
    assert cached["latitude"] == 48.8566
    assert cached["country"] == "France"
    assert cached["timezone"] == "Europe/Paris"


async def test_malformed_cache_entry_is_evicted_when_regeocoding_fails(monkeypatch) -> None:
    store = MemoryStore()
    service = GeocodingService("https://example.invalid/search", store)
    await store.put(
        "paris",
        {
            "latitude": 48.85,
            "longitude": 2.35,
            "name": "Paris",
            "country": None,
            "timezone": "Europe/Paris",
        },
    )

    async def failing_geocode(session: object, location: str) -> LocationData:
        raise ToolError("Geocoding service unavailable")

    monkeypatch.setattr(service, "geocode_location", failing_geocode)
    with pytest.raises(ToolError, match="Geocoding service unavailable"):
        await service.get_location_coordinates(FakeSession(), "Paris")  # type: ignore[arg-type]

    assert await store.get("paris") is None


@pytest.mark.parametrize(
    "provider_result",
    [
        {
            "latitude": 48.85,
            "longitude": 2.35,
            "name": "Paris",
            "country": None,
            "timezone": "Europe/Paris",
        },
        {"latitude": None, "longitude": 2.35, "name": "Paris", "timezone": "Europe/Paris"},
        {"latitude": 48.85, "longitude": 2.35, "name": None, "timezone": "Europe/Paris"},
        {"latitude": True, "longitude": 2.35, "name": "Paris", "timezone": "Europe/Paris"},
        {"latitude": "NaN", "longitude": 2.35, "name": "Paris", "timezone": "Europe/Paris"},
    ],
)
async def test_malformed_provider_result_is_not_cached(
    provider_result: dict[str, object],
) -> None:
    store = MemoryStore()
    service = GeocodingService("https://example.invalid/search", store)
    session = FakeSession(FakeResponse(status=200, payload={"results": [provider_result]}))

    with pytest.raises(ValidationError):
        await service.get_location_coordinates(session, "Paris")  # type: ignore[arg-type]

    assert await store.get("paris") is None
