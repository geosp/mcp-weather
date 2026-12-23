import json
import logging

import pytest
from aiohttp import ClientError
from fastmcp.exceptions import ToolError
from key_value.aio.stores.memory import MemoryStore
from key_value.aio.stores.null import NullStore
from pydantic import ValidationError

from mcp_weather.config import WeatherAPIConfig
from mcp_weather.geocoding_service import GeocodingService
from mcp_weather.location_data import LocationData
from mcp_weather.shared.correlation import request_context
from mcp_weather.shared.http_utils import MalformedProviderPayloadError, read_provider_json
from mcp_weather.weather_service import WeatherService


class FakeContent:
    def __init__(self, raw: bytes, chunk_size: int = 7) -> None:
        self._raw = raw
        self._chunk_size = chunk_size
        self._offset = 0

    async def read(self, n: int = -1) -> bytes:
        if self._offset >= len(self._raw):
            return b""
        limit = self._chunk_size if n < 0 else min(n, self._chunk_size)
        piece = self._raw[self._offset : self._offset + limit]
        self._offset += len(piece)
        return piece


class FakeResponse:
    def __init__(
        self,
        status: int = 200,
        text: str = "",
        payload: dict | None = None,
        raw: bytes | None = None,
    ) -> None:
        self.status = status
        self._text = text
        self._payload = payload if payload is not None else {}
        self.content = FakeContent(raw if raw is not None else json.dumps(self._payload).encode())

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


async def test_weather_non_200_returns_fixed_tool_error_without_body(caplog) -> None:
    caplog.set_level(logging.INFO, logger="mcp_weather")
    session = FakeSession(FakeResponse(status=502, text="SECRET_UPSTREAM_BODY"))

    with request_context("request-weather-502"), pytest.raises(ToolError) as excinfo:
        await make_weather_service()._fetch_weather(
            session,
            30.0,
            -84.0,  # type: ignore[arg-type]
            hours=12,
        )

    assert excinfo.value.__cause__ is None
    assert str(excinfo.value) == "Weather service unavailable"
    assert "SECRET" not in str(excinfo.value)
    records = [r for r in caplog.records if r.name == "mcp_weather.weather_service"]
    assert records
    assert all(getattr(r, "request_id", None) == "request-weather-502" for r in records)
    assert "SECRET_UPSTREAM_BODY" not in caplog.text


@pytest.mark.parametrize("error", [ClientError("SECRET_NETWORK"), TimeoutError("SECRET_TIMEOUT")])
async def test_weather_provider_error_returns_fixed_tool_error_without_cause(
    error: Exception,
) -> None:
    session = FakeSession(error=error)

    with pytest.raises(ToolError) as excinfo:
        await make_weather_service()._fetch_weather(session, 30.0, -84.0, hours=12)  # type: ignore[arg-type]

    assert excinfo.value.__cause__ is None
    assert str(excinfo.value) == "Weather service unavailable"


async def test_weather_unexpected_error_propagates() -> None:
    session = FakeSession(error=RuntimeError("SECRET_RUNTIME"))

    with pytest.raises(RuntimeError, match="SECRET_RUNTIME"):
        await make_weather_service()._fetch_weather(session, 30.0, -84.0, hours=12)  # type: ignore[arg-type]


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


async def test_weather_malformed_200_json_maps_to_malformed_payload(caplog) -> None:
    session = FakeSession(FakeResponse(status=200, raw=b"SECRET_BAD_JSON"))
    caplog.set_level(logging.INFO, logger="mcp_weather")
    with request_context("test-request-id"), pytest.raises(MalformedProviderPayloadError):
        await make_weather_service()._fetch_weather(
            session,
            30.0,
            -84.0,  # type: ignore[arg-type]
            hours=12,
        )
    assert "SECRET_BAD_JSON" not in caplog.text


async def test_weather_daily_malformed_200_json_maps_to_malformed_payload() -> None:
    session = FakeSession(FakeResponse(status=200, raw=b"SECRET_BAD_JSON"))
    with pytest.raises(MalformedProviderPayloadError):
        await make_weather_service()._fetch_weather(session, 30.0, -84.0, days=3)  # type: ignore[arg-type]


async def test_weather_daily_body_read_client_error_maps_to_fixed_tool_error() -> None:
    class FailingContent:
        async def read(self, n: int = -1) -> bytes:
            raise ClientError("SECRET_BODY_READ")

    response = FakeResponse(status=200)
    response.content = FailingContent()  # type: ignore[assignment]
    session = FakeSession(response)

    with pytest.raises(ToolError) as excinfo:
        await make_weather_service()._fetch_weather(session, 30.0, -84.0, days=3)  # type: ignore[arg-type]

    assert excinfo.value.__cause__ is None
    assert str(excinfo.value) == "Weather service unavailable"


async def test_geocoding_malformed_200_json_maps_to_malformed_payload() -> None:
    session = FakeSession(FakeResponse(status=200, raw=b"SECRET_BAD_JSON"))
    with pytest.raises(MalformedProviderPayloadError):
        await make_geocoding_service().geocode_location(session, "Paris")  # type: ignore[arg-type]


async def test_provider_errors_log_correlation_without_exception_text(caplog) -> None:
    caplog.set_level(logging.INFO, logger="mcp_weather")
    session = FakeSession(error=RuntimeError("SECRET_RUNTIME"))

    with request_context("test-request-id"), pytest.raises(RuntimeError):
        await make_weather_service()._fetch_weather(
            session,
            30.0,
            -84.0,  # type: ignore[arg-type]
            hours=12,
        )

    records = [record for record in caplog.records if record.name == "mcp_weather.weather_service"]
    assert records
    assert all(getattr(record, "request_id", None) == "test-request-id" for record in records)
    assert all("SECRET_RUNTIME" not in record.getMessage() for record in records)
    assert all("SECRET_RUNTIME" not in repr(getattr(record, "__dict__", {})) for record in records)


async def test_weather_body_read_client_error_maps_to_fixed_tool_error() -> None:
    class FailingContent:
        async def read(self, n: int = -1) -> bytes:
            raise ClientError("SECRET_BODY_READ")

    response = FakeResponse(status=200)
    response.content = FailingContent()  # type: ignore[assignment]
    session = FakeSession(response)

    with pytest.raises(ToolError) as excinfo:
        await make_weather_service()._fetch_weather(session, 30.0, -84.0, hours=12)  # type: ignore[arg-type]

    assert excinfo.value.__cause__ is None
    assert str(excinfo.value) == "Weather service unavailable"


async def test_geocoding_copies_country_code_from_provider() -> None:
    session = FakeSession(
        FakeResponse(
            status=200,
            payload={
                "results": [
                    {
                        "latitude": 30.4383,
                        "longitude": -84.2807,
                        "name": "Tallahassee",
                        "country": "United States",
                        "country_code": "us",
                        "timezone": "America/New_York",
                    }
                ]
            },
        )
    )
    result = await make_geocoding_service().geocode_location(session, "Tallahassee")  # type: ignore[arg-type]
    assert result.country_code == "US"


async def test_read_provider_json_reads_chunked_body_to_eof() -> None:
    payload = {"ok": "value", "list": list(range(30))}
    raw = json.dumps(payload).encode()
    response = FakeResponse(status=200, raw=raw)
    response.content = FakeContent(raw, chunk_size=3)

    assert await read_provider_json(response) == payload


async def test_read_provider_json_boundary_2_mib_cap() -> None:
    prefix = b'{"x":"'
    suffix = b'"}'
    payload_size = 2 * 1024 * 1024
    pad = payload_size - len(prefix) - len(suffix)
    raw_ok = prefix + (b"a" * pad) + suffix
    assert len(raw_ok) == payload_size
    response = FakeResponse(status=200, raw=raw_ok)
    response.content = FakeContent(raw_ok, chunk_size=8192)
    data = await read_provider_json(response)
    assert len(data["x"]) == pad

    raw_big = prefix + (b"a" * (pad + 1)) + suffix
    response = FakeResponse(status=200, raw=raw_big)
    response.content = FakeContent(raw_big, chunk_size=8192)
    with pytest.raises(MalformedProviderPayloadError):
        await read_provider_json(response)


async def test_geocoding_body_read_client_error_maps_to_fixed_tool_error(caplog) -> None:
    class FailingContent:
        async def read(self, n: int = -1) -> bytes:
            raise ClientError("SECRET_BODY_READ")

    caplog.set_level(logging.INFO, logger="mcp_weather")
    response = FakeResponse(status=200)
    response.content = FailingContent()  # type: ignore[assignment]
    session = FakeSession(response)

    with request_context("request-geocoding-body"), pytest.raises(ToolError) as excinfo:
        await make_geocoding_service().geocode_location(session, "Paris")  # type: ignore[arg-type]
    assert str(excinfo.value) == "Geocoding service unavailable"
    records = [r for r in caplog.records if r.name == "mcp_weather.geocoding_service"]
    assert records
    assert all(r.request_id == "request-geocoding-body" for r in records)
    assert all("SECRET_BODY_READ" not in r.getMessage() for r in records)
    assert all("SECRET_BODY_READ" not in repr(r.__dict__) for r in records)

    response = FakeResponse(status=200)
    response.content = FailingContent()  # type: ignore[assignment]
    session = FakeSession(response)

    with pytest.raises(ToolError) as excinfo:
        await make_geocoding_service().geocode_location(session, "Paris")  # type: ignore[arg-type]
    assert excinfo.value.__cause__ is None
    assert str(excinfo.value) == "Geocoding service unavailable"


async def test_read_provider_json_rejects_unreadable_response_content() -> None:
    response = FakeResponse(status=200)
    response.content = None  # type: ignore[assignment]
    with pytest.raises(MalformedProviderPayloadError):
        await read_provider_json(response)
