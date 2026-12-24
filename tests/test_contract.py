from types import SimpleNamespace

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError
from jsonschema import validate
from pydantic import BaseModel, ValidationError

from mcp_weather.config import AppConfig, WeatherServerConfig
from mcp_weather.features.geocoding.models import GeocodingResponse
from mcp_weather.features.hourly_weather.models import (
    CurrentConditions,
    HourlyForecast,
    WeatherResponse,
)
from mcp_weather.location_data import LocationData
from mcp_weather.server import WeatherMCPServer, WeatherMCPService
from mcp_weather.shared.correlation import get_request_id
from mcp_weather.shared.http_utils import MalformedProviderPayloadError
from mcp_weather.shared.models import (
    Coordinates,
    Measurement,
    WindData,
    WindDirection,
)


def sample_weather_response(request_id: str | None = None) -> WeatherResponse:
    return WeatherResponse(
        location="Tallahassee",
        country="United States",
        coordinates=Coordinates(latitude=30.4383, longitude=-84.2807),
        timezone="America/New_York",
        current_conditions=CurrentConditions(
            temperature=Measurement(value=22.5, unit="°C"),
            feels_like=Measurement(value=21.8, unit="°C"),
            humidity=Measurement(value=65, unit="%"),
            precipitation=Measurement(value=0.0, unit="mm"),
            wind=WindData(
                speed=15.3,
                gust_speed=25.0,
                direction_degrees=245.0,
                direction="WSW",
                unit="km/h",
            ),
            weather="Partly cloudy",
            weather_code=2,
            time="2024-01-15T14:30:00-05:00",
            is_day=True,
            cloud_cover=Measurement(value=40, unit="%"),
            uv_index=Measurement(value=3.2, unit="UV index"),
            rain=Measurement(value=0.0, unit="mm"),
            showers=Measurement(value=0.0, unit="mm"),
            snowfall=Measurement(value=0.0, unit="cm"),
        ),
        hourly_forecast=[
            HourlyForecast(
                time="2024-01-15T15:00:00-05:00",
                temperature=Measurement(value=23.0, unit="°C"),
                precipitation_probability=Measurement(value=20, unit="%"),
                precipitation=Measurement(value=0.1, unit="mm"),
                weather="Partly cloudy",
                weather_code=2,
                feels_like=Measurement(value=22.0, unit="°C"),
                humidity=Measurement(value=60, unit="%"),
                wind_gusts=Measurement(value=20.0, unit="km/h"),
                wind_direction=WindDirection(degrees=245.0, cardinal="WSW"),
                cloud_cover=Measurement(value=30, unit="%"),
                uv_index=Measurement(value=1.0, unit="UV index"),
                rain=Measurement(value=0.05, unit="mm"),
                showers=Measurement(value=0.02, unit="mm"),
                snowfall=Measurement(value=0.0, unit="cm"),
                snow_depth=Measurement(value=0.0, unit="m"),
                wind_speed=Measurement(value=12.5, unit="km/h"),
                is_day=True,
            )
        ],
        unit_system="metric",
        requested_hours=12,
        retrieved_at="2024-01-15T19:30:00Z",
        current_age_seconds=0,
        request_id=request_id or "test-request-id",
    )


def sample_location_data() -> LocationData:
    return LocationData(
        latitude=30.4383,
        longitude=-84.2807,
        name="Tallahassee",
        country="United States",
        timezone="America/New_York",
    )


def build_app(
    monkeypatch: pytest.MonkeyPatch,
    *,
    tool_discovery: str = "eager",
    weather_error: Exception | None = None,
    geocode_error: Exception | None = None,
    weather_response: WeatherResponse | None = None,
    location_data: LocationData | None = None,
):
    config = AppConfig(
        server=WeatherServerConfig(
            transport="stdio", auth_enabled=False, tool_discovery=tool_discovery
        )
    )
    service = WeatherMCPService(config)
    service.initialize()
    assert service.weather_service is not None
    assert service.geocoding_service is not None

    async def fake_weather(
        location: str, hours: int = 12, units: str = "metric"
    ) -> WeatherResponse:
        if weather_error is not None:
            raise weather_error
        return (
            weather_response
            if weather_response is not None
            else sample_weather_response(request_id=get_request_id() or "direct")
        )

    async def fake_geocode(session: object, location: str) -> LocationData:
        if geocode_error is not None:
            raise geocode_error
        return location_data if location_data is not None else sample_location_data()

    monkeypatch.setattr(service.weather_service, "get_weather", fake_weather)
    monkeypatch.setattr(service.geocoding_service, "get_location_coordinates", fake_geocode)
    return WeatherMCPServer(config.server, service).create_mcp_app()


async def test_eager_server_lists_tools_and_validates_typed_outputs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = build_app(monkeypatch)

    async with Client(app) as client:
        tools = {tool.name: tool for tool in await client.list_tools()}
        assert set(tools) == {"get_hourly_weather", "geocode_location"}

        weather = await client.call_tool(
            "get_hourly_weather", {"location": "Tallahassee"}, raise_on_error=False
        )
        assert weather.is_error is False
        assert weather.structured_content is not None
        weather_schema = tools["get_hourly_weather"].output_schema
        assert weather_schema is not None
        validate(weather.structured_content, weather_schema)
        assert set(weather.structured_content) == {
            "location",
            "country",
            "coordinates",
            "timezone",
            "current_conditions",
            "hourly_forecast",
            "data_source",
            "unit_system",
            "requested_hours",
            "retrieved_at",
            "current_age_seconds",
            "current_source",
            "forecast_source",
            "request_id",
        }

        geocode = await client.call_tool(
            "geocode_location", {"location": "Tallahassee"}, raise_on_error=False
        )
        assert geocode.is_error is False
        assert geocode.structured_content is not None
        geocode_schema = tools["geocode_location"].output_schema
        assert geocode_schema is not None
        validate(geocode.structured_content, geocode_schema)
        assert set(geocode.structured_content) == {
            "location",
            "country",
            "coordinates",
            "timezone",
            "request_id",
        }
        assert set(geocode.structured_content["coordinates"]) == {"latitude", "longitude"}


async def test_dynamic_server_uses_search_and_call_tool(monkeypatch: pytest.MonkeyPatch) -> None:
    app = build_app(monkeypatch, tool_discovery="dynamic")

    async with Client(app) as client:
        names = {tool.name for tool in await client.list_tools()}
        assert {"search_tools", "call_tool"} <= names
        assert "get_hourly_weather" not in names

        search = await client.call_tool(
            "search_tools", {"query": "get_hourly_weather"}, raise_on_error=False
        )
        assert search.is_error is False

        result = await client.call_tool(
            "call_tool",
            {"name": "get_hourly_weather", "arguments": {"location": "Tallahassee"}},
            raise_on_error=False,
        )
        assert result.is_error is False
        assert result.structured_content is not None
        assert result.structured_content["location"] == "Tallahassee"


@pytest.mark.parametrize("tool_name", ["get_hourly_weather", "geocode_location"])
@pytest.mark.parametrize("location", ["", "   ", "x" * 101])
async def test_invalid_locations_return_tool_error(
    monkeypatch: pytest.MonkeyPatch, tool_name: str, location: str
) -> None:
    app = build_app(monkeypatch)

    async with Client(app) as client:
        result = await client.call_tool(tool_name, {"location": location}, raise_on_error=False)

    assert result.is_error is True
    assert result.structured_content is not None
    error = result.structured_content["error"]
    assert error["code"] == "tool_error"
    assert error["message"] == "Invalid location"


async def test_geocoder_miss_maps_to_tool_error(monkeypatch: pytest.MonkeyPatch) -> None:
    app = build_app(monkeypatch, geocode_error=ToolError("Location not found"))

    async with Client(app) as client:
        result = await client.call_tool(
            "geocode_location", {"location": "Nowhere"}, raise_on_error=False
        )

    assert result.is_error is True
    assert result.structured_content is not None
    assert result.structured_content["error"] == {
        "code": "tool_error",
        "message": "Location not found",
    }


def test_geocoding_response_model_fields() -> None:
    response = GeocodingResponse(
        location="Tallahassee",
        country="United States",
        coordinates=Coordinates(latitude=30.4383, longitude=-84.2807),
        timezone="America/New_York",
        request_id="test-request-id",
    )
    assert response.coordinates.latitude == 30.4383


@pytest.mark.parametrize("tool_name", ["get_hourly_weather", "geocode_location"])
@pytest.mark.parametrize("arguments", [{}, {"location": 123}])
async def test_schema_errors_for_both_tools(
    monkeypatch: pytest.MonkeyPatch, tool_name: str, arguments: dict[str, object]
) -> None:
    app = build_app(monkeypatch)

    async with Client(app) as client:
        result = await client.call_tool(tool_name, arguments, raise_on_error=False)

    assert result.is_error is True
    assert result.structured_content is not None
    assert result.structured_content["error"]["code"] == "invalid_arguments"


async def test_dynamic_call_tool_supports_geocode_location(monkeypatch: pytest.MonkeyPatch) -> None:
    app = build_app(monkeypatch, tool_discovery="dynamic")

    async with Client(app) as client:
        result = await client.call_tool(
            "call_tool",
            {"name": "geocode_location", "arguments": {"location": "Tallahassee"}},
            raise_on_error=False,
        )

    assert result.is_error is False
    assert result.structured_content is not None
    assert set(result.structured_content) == {
        "location",
        "country",
        "coordinates",
        "timezone",
        "request_id",
    }


@pytest.mark.parametrize(
    ("tool_name", "error", "expected_message"),
    [
        (
            "get_hourly_weather",
            ToolError("Weather service unavailable"),
            "Weather service unavailable",
        ),
        (
            "geocode_location",
            ToolError("Geocoding service unavailable"),
            "Geocoding service unavailable",
        ),
    ],
)
async def test_upstream_tool_errors_for_both_tools(
    monkeypatch: pytest.MonkeyPatch, tool_name: str, error: ToolError, expected_message: str
) -> None:
    kwargs = (
        {"weather_error": error} if tool_name == "get_hourly_weather" else {"geocode_error": error}
    )
    app = build_app(monkeypatch, **kwargs)

    async with Client(app) as client:
        result = await client.call_tool(tool_name, {"location": "X"}, raise_on_error=False)

    assert result.is_error is True
    assert result.structured_content == {
        "error": {"code": "tool_error", "message": expected_message}
    }


def make_validation_error() -> ValidationError:
    class Model(BaseModel):
        value: int

    try:
        Model(value="bad")
    except ValidationError as exc:
        return exc
    raise AssertionError("expected a ValidationError")


async def test_bad_location_data_coordinate_maps_to_internal_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bad_location = SimpleNamespace(
        latitude="bad",
        longitude=1.0,
        name="X",
        country="Y",
        timezone="UTC",
    )
    app = build_app(monkeypatch, location_data=bad_location)  # type: ignore[arg-type]

    async with Client(app) as client:
        result = await client.call_tool("geocode_location", {"location": "X"}, raise_on_error=False)

    assert result.is_error is True
    assert result.structured_content is not None
    assert result.structured_content["error"]["code"] == "internal_error"


@pytest.mark.parametrize("tool_name", ["get_hourly_weather", "geocode_location"])
async def test_validation_error_map_key_errors_to_internal_error(
    monkeypatch: pytest.MonkeyPatch, tool_name: str
) -> None:
    kwargs = (
        {"weather_error": make_validation_error()}
        if tool_name == "get_hourly_weather"
        else {"geocode_error": make_validation_error()}
    )
    app = build_app(monkeypatch, **kwargs)

    async with Client(app) as client:
        result = await client.call_tool(tool_name, {"location": "X"}, raise_on_error=False)

    assert result.is_error is True
    assert result.structured_content is not None
    assert result.structured_content["error"]["code"] == "internal_error"


@pytest.mark.parametrize("tool_name", ["get_hourly_weather", "geocode_location"])
async def test_unexpected_exception_generic_message(
    monkeypatch: pytest.MonkeyPatch, tool_name: str
) -> None:
    kwargs = (
        {"weather_error": RuntimeError("SECRET_RUNTIME")}
        if tool_name == "get_hourly_weather"
        else {"geocode_error": RuntimeError("SECRET_RUNTIME")}
    )
    app = build_app(monkeypatch, **kwargs)

    async with Client(app) as client:
        result = await client.call_tool(tool_name, {"location": "X"}, raise_on_error=False)

    assert result.is_error is True
    assert result.structured_content is not None
    error = result.structured_content["error"]
    assert error["code"] == "internal_error"
    assert "SECRET_RUNTIME" not in error["message"]
    assert error["message"].startswith("Tool ")
    assert "failed with an internal error" in error["message"]
    assert len(error["message"]) <= 500


def test_compat_models_reexports_are_canonical() -> None:
    import mcp_weather.models as compat
    from mcp_weather.features.geocoding import models as geocoding
    from mcp_weather.features.hourly_weather import models as hourly
    from mcp_weather.location_data import LocationData as CanonicalLocationData
    from mcp_weather.shared import models as shared

    assert compat.CurrentConditions is hourly.CurrentConditions
    assert compat.ForecastRequest is hourly.ForecastRequest
    assert compat.HourlyForecast is hourly.HourlyForecast
    assert compat.WeatherRequest is hourly.WeatherRequest
    assert compat.WeatherResponse is hourly.WeatherResponse
    assert compat.Coordinates is shared.Coordinates
    assert compat.LocationInfo is shared.LocationInfo
    assert compat.Measurement is shared.Measurement
    assert compat.WindData is shared.WindData
    assert compat.LocationData is CanonicalLocationData
    assert geocoding.GeocodingResponse.model_fields["coordinates"].annotation is shared.Coordinates


@pytest.mark.parametrize(
    "arguments",
    [
        {"location": "Tallahassee", "hours": 0},
        {"location": "Tallahassee", "hours": 49},
        {"location": "Tallahassee", "hours": True},
        {"location": "Tallahassee", "hours": "12"},
        {"location": "Tallahassee", "hours": 12.0},
        {"location": "Tallahassee", "units": "kelvin"},
    ],
)
async def test_hourly_schema_rejects_invalid_horizon_or_units(
    monkeypatch: pytest.MonkeyPatch, arguments: dict[str, object]
) -> None:
    app = build_app(monkeypatch)
    async with Client(app) as client:
        result = await client.call_tool("get_hourly_weather", arguments, raise_on_error=False)
    assert result.is_error is True
    assert result.structured_content is not None
    assert result.structured_content["error"]["code"] == "invalid_arguments"


async def test_geocode_request_id_is_present(monkeypatch: pytest.MonkeyPatch) -> None:
    app = build_app(monkeypatch)
    async with Client(app) as client:
        result = await client.call_tool("geocode_location", {"location": "Tallahassee"})
    assert result.structured_content is not None
    assert result.structured_content["request_id"]


async def test_request_ids_differ_between_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    app = build_app(monkeypatch)
    async with Client(app) as client:
        first = await client.call_tool("get_hourly_weather", {"location": "Tallahassee"})
        second = await client.call_tool("get_hourly_weather", {"location": "Tallahassee"})
    assert first.structured_content["request_id"] != second.structured_content["request_id"]


async def test_tool_handler_logs_carry_request_id(monkeypatch: pytest.MonkeyPatch, caplog) -> None:
    import logging

    caplog.set_level(logging.INFO, logger="mcp_weather")
    app = build_app(monkeypatch)
    async with Client(app) as client:
        result = await client.call_tool("get_hourly_weather", {"location": "Tallahassee"})
    assert result.structured_content is not None
    request_id = result.structured_content["request_id"]
    records = [
        record
        for record in caplog.records
        if record.name == "mcp_weather.features.hourly_weather.tool"
    ]
    assert records
    assert any(getattr(record, "request_id", None) == request_id for record in records)


async def test_dynamic_inner_tool_logs_reuse_outer_request_id(
    monkeypatch: pytest.MonkeyPatch, caplog
) -> None:
    import logging

    caplog.set_level(logging.INFO, logger="mcp_weather")
    app = build_app(monkeypatch, tool_discovery="dynamic")
    async with Client(app) as client:
        result = await client.call_tool(
            "call_tool",
            {"name": "get_hourly_weather", "arguments": {"location": "Tallahassee"}},
        )
    assert result.structured_content is not None
    request_id = result.structured_content["request_id"]
    records = [
        record
        for record in caplog.records
        if record.name == "mcp_weather.features.hourly_weather.tool"
    ]
    assert records
    assert all(getattr(record, "request_id", None) == request_id for record in records)


@pytest.mark.parametrize("tool_name", ["get_hourly_weather", "geocode_location"])
async def test_malformed_provider_maps_to_internal_error(
    monkeypatch: pytest.MonkeyPatch, tool_name: str
) -> None:
    error = MalformedProviderPayloadError("malformed")
    if tool_name == "get_hourly_weather":
        app = build_app(monkeypatch, weather_error=error)
        arguments = {"location": "Tallahassee"}
    else:
        app = build_app(monkeypatch, geocode_error=error)
        arguments = {"location": "Tallahassee"}
    async with Client(app) as client:
        result = await client.call_tool(tool_name, arguments, raise_on_error=False)
    assert result.is_error is True
    assert result.structured_content is not None
    assert result.structured_content["error"]["code"] == "internal_error"
