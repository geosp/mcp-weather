import pytest
from aiohttp import ClientError
from fastmcp.exceptions import ToolError
from key_value.aio.stores.memory import MemoryStore
from key_value.aio.stores.null import NullStore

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


async def test_weather_client_error_returns_fixed_tool_error_without_cause() -> None:
    session = FakeSession(error=ClientError("SECRET_NETWORK"))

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


async def test_geocoding_client_error_returns_fixed_tool_error_without_cause() -> None:
    session = FakeSession(error=ClientError("SECRET_NETWORK"))

    with pytest.raises(ToolError) as excinfo:
        await make_geocoding_service().geocode_location(session, "Nowhere")  # type: ignore[arg-type]

    assert excinfo.value.__cause__ is None
    assert str(excinfo.value) == "Geocoding service unavailable"


async def test_geocoding_unexpected_error_propagates() -> None:
    session = FakeSession(error=RuntimeError("SECRET_RUNTIME"))

    with pytest.raises(RuntimeError, match="SECRET_RUNTIME"):
        await make_geocoding_service().geocode_location(session, "Nowhere")  # type: ignore[arg-type]


async def test_malformed_cache_entry_is_evicted_and_regeocoded(monkeypatch) -> None:
    store = MemoryStore()
    service = GeocodingService("https://example.invalid/search", store)
    await store.put(
        "paris",
        {
            "latitude": None,
            "longitude": 2.0,
            "name": "Paris",
            "country": "France",
            "timezone": "Europe/Paris",
        },
    )

    async def fake_geocode(session: object, location: str) -> LocationData:
        return LocationData(
            latitude=48.85,
            longitude=2.35,
            name="Paris",
            country="France",
            timezone="Europe/Paris",
        )

    monkeypatch.setattr(service, "geocode_location", fake_geocode)
    result = await service.get_location_coordinates(FakeSession(), "Paris")  # type: ignore[arg-type]

    assert result.latitude == 48.85
    cached = await store.get("paris")
    assert cached is not None
    assert cached["latitude"] == 48.85
