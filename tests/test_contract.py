from types import SimpleNamespace

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError
from jsonschema import validate
from pydantic import BaseModel, ValidationError

from mcp_weather.config import AppConfig, WeatherServerConfig
from mcp_weather.features.daily_weather.models import (
    DailyForecast,
    DailyWeatherRequest,
    DailyWeatherResponse,
)
from mcp_weather.features.geocoding.models import GeocodingResponse
from mcp_weather.features.hourly_weather.models import (
    CurrentConditions,
    HourlyForecast,
    WeatherResponse,
)
from mcp_weather.features.weather_alerts.models import (
    ALERT_COVERAGE_SCOPE,
    AlertCoverage,
    WeatherAlert,
    WeatherAlertsRequest,
    WeatherAlertsResponse,
)
from mcp_weather.location_data import LocationData
from mcp_weather.server import WeatherMCPServer, WeatherMCPService
from mcp_weather.shared.correlation import get_request_id
from mcp_weather.shared.http_utils import MalformedProviderPayloadError
from mcp_weather.shared.models import (
    Coordinates,
    LocationRequest,
    Measurement,
    UnitChoice,
    UnitSystem,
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


def sample_daily_response(request_id: str | None = None) -> DailyWeatherResponse:
    return DailyWeatherResponse(
        location="Tallahassee",
        country="United States",
        coordinates=Coordinates(latitude=30.4383, longitude=-84.2807),
        timezone="America/New_York",
        requested_days=7,
        unit_system="metric",
        retrieved_at="2024-01-15T19:30:00Z",
        forecast_source="Open-Meteo model forecast",
        request_id=request_id or "test-request-id",
        daily_forecast=[
            DailyForecast(
                date="2024-01-15",
                weather="Partly cloudy",
                weather_code=2,
                temperature_max=Measurement(value=24.0, unit="°C"),
                temperature_min=Measurement(value=14.0, unit="°C"),
                feels_like_max=Measurement(value=23.5, unit="°C"),
                feels_like_min=Measurement(value=13.0, unit="°C"),
                precipitation_probability_max=Measurement(value=20, unit="%"),
                precipitation_total=Measurement(value=0.4, unit="mm"),
                wind_speed_max=Measurement(value=18.0, unit="km/h"),
                wind_gusts_max=Measurement(value=30.0, unit="km/h"),
                wind_direction=WindDirection(degrees=245.0, cardinal="WSW"),
                sunrise="2024-01-15T07:30:00-05:00",
                sunset="2024-01-15T17:45:00-05:00",
                uv_index_max=Measurement(value=4.5, unit="UV index"),
            )
        ],
    )


def sample_alert(alert_id: str = "alert-1") -> WeatherAlert:
    return WeatherAlert(
        id=alert_id,
        event="Flood Watch",
        severity="Severe",
        urgency="Future",
        certainty="Possible",
        headline="Flood Watch issued for example area",
        description="Official provider description.",
        instruction="Official provider instructions.",
        area_desc="Example County",
        status="Actual",
        message_type="Alert",
        sent="2026-12-22T12:00:00-05:00",
        effective="2026-12-22T12:00:00-05:00",
        onset="2026-12-23T06:00:00-05:00",
        ends="2026-12-24T06:00:00-05:00",
        expires="2026-12-23T12:00:00-05:00",
        sender_name="NWS Tallahassee FL",
        source_url="https://api.weather.gov/alerts/alert-1",
        source_id="urn:oid:alert-1",
    )


def sample_alerts_response(
    request_id: str | None = None,
    *,
    status: str = "success",
    alerts: list[WeatherAlert] | None = None,
) -> WeatherAlertsResponse:
    if status == "success" and alerts is None:
        alerts = [sample_alert()]
    if status != "success":
        alerts = None
    supported = status != "unsupported"
    return WeatherAlertsResponse(
        location="Tallahassee",
        country="United States",
        coordinates=Coordinates(latitude=30.4383, longitude=-84.2807),
        timezone="America/New_York",
        provider="NWS",
        coverage=AlertCoverage(
            supported=supported,
            office="TAE",
            forecast_zone="FLZ017",
            county="FLC073",
        ),
        retrieved_at="2026-12-22T17:00:00Z",
        status=status,  # type: ignore[arg-type]
        alerts=alerts,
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
    daily_error: Exception | None = None,
    alerts_error: Exception | None = None,
    geocode_error: Exception | None = None,
    weather_response: WeatherResponse | None = None,
    daily_response: DailyWeatherResponse | None = None,
    alerts_response: WeatherAlertsResponse | None = None,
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
    assert service.alerts_service is not None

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

    async def fake_daily_weather(
        location: str, days: int = 7, units: str = "metric"
    ) -> DailyWeatherResponse:
        if daily_error is not None:
            raise daily_error
        return (
            daily_response
            if daily_response is not None
            else sample_daily_response(request_id=get_request_id() or "direct")
        )

    async def fake_alerts(session: object, location: str) -> WeatherAlertsResponse:
        if alerts_error is not None:
            raise alerts_error
        return (
            alerts_response
            if alerts_response is not None
            else sample_alerts_response(request_id=get_request_id() or "direct")
        )

    async def fake_geocode(session: object, location: str) -> LocationData:
        if geocode_error is not None:
            raise geocode_error
        return location_data if location_data is not None else sample_location_data()

    monkeypatch.setattr(service.weather_service, "get_weather", fake_weather)
    monkeypatch.setattr(service.weather_service, "get_daily_weather", fake_daily_weather)
    monkeypatch.setattr(service.alerts_service, "get_weather_alerts", fake_alerts)
    monkeypatch.setattr(service.geocoding_service, "get_location_coordinates", fake_geocode)
    return WeatherMCPServer(config.server, service).create_mcp_app()


async def test_eager_server_lists_tools_and_validates_typed_outputs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = build_app(monkeypatch)

    async with Client(app) as client:
        tools = {tool.name: tool for tool in await client.list_tools()}
        assert set(tools) == {
            "get_hourly_weather",
            "get_daily_weather",
            "get_weather_alerts",
            "geocode_location",
        }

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

        daily = await client.call_tool(
            "get_daily_weather", {"location": "Tallahassee"}, raise_on_error=False
        )
        assert daily.is_error is False
        assert daily.structured_content is not None
        daily_schema = tools["get_daily_weather"].output_schema
        assert daily_schema is not None
        validate(daily.structured_content, daily_schema)
        assert set(daily.structured_content) == {
            "location",
            "country",
            "coordinates",
            "timezone",
            "requested_days",
            "unit_system",
            "retrieved_at",
            "forecast_source",
            "data_source",
            "request_id",
            "daily_forecast",
        }
        assert set(daily.structured_content["daily_forecast"][0]) == {
            "date",
            "weather",
            "weather_code",
            "temperature_max",
            "temperature_min",
            "feels_like_max",
            "feels_like_min",
            "precipitation_probability_max",
            "precipitation_total",
            "wind_speed_max",
            "wind_gusts_max",
            "wind_direction",
            "sunrise",
            "sunset",
            "uv_index_max",
        }
        assert "current_source" not in daily.structured_content

        alerts = await client.call_tool(
            "get_weather_alerts", {"location": "Tallahassee"}, raise_on_error=False
        )
        assert alerts.is_error is False
        assert alerts.structured_content is not None
        alerts_schema = tools["get_weather_alerts"].output_schema
        assert alerts_schema is not None
        validate(alerts.structured_content, alerts_schema)
        assert set(alerts.structured_content) == {
            "location",
            "country",
            "coordinates",
            "timezone",
            "provider",
            "coverage",
            "retrieved_at",
            "status",
            "alerts",
            "request_id",
        }
        assert set(alerts.structured_content["coverage"]) == {
            "provider",
            "scope",
            "supported",
            "office",
            "forecast_zone",
            "county",
        }
        assert set(alerts.structured_content["alerts"][0]) == {
            "id",
            "event",
            "severity",
            "urgency",
            "certainty",
            "headline",
            "description",
            "instruction",
            "area_desc",
            "status",
            "message_type",
            "sent",
            "effective",
            "onset",
            "ends",
            "expires",
            "sender_name",
            "source_url",
            "source_id",
        }
        assert alerts.structured_content["status"] == "success"
        assert alerts.structured_content["provider"] == "NWS"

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
        assert {"search_tools", "call_tool", "get_instructions"} <= names
        assert "get_hourly_weather" not in names
        assert "get_daily_weather" not in names
        assert "get_weather_alerts" not in names
        assert "geocode_location" not in names

        instructions = await client.call_tool("get_instructions", {}, raise_on_error=False)
        assert instructions.is_error is False
        assert "get_weather_alerts" in instructions.content[0].text
        assert "status" in instructions.content[0].text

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

        daily = await client.call_tool(
            "call_tool",
            {"name": "get_daily_weather", "arguments": {"location": "Tallahassee"}},
            raise_on_error=False,
        )
        assert daily.is_error is False
        assert daily.structured_content is not None
        assert daily.structured_content["location"] == "Tallahassee"
        assert daily.structured_content["requested_days"] == 7

        alerts = await client.call_tool(
            "call_tool",
            {"name": "get_weather_alerts", "arguments": {"location": "Tallahassee"}},
            raise_on_error=False,
        )
        assert alerts.is_error is False
        assert alerts.structured_content is not None
        assert alerts.structured_content["status"] == "success"
        assert alerts.structured_content["provider"] == "NWS"

        geocode = await client.call_tool(
            "call_tool",
            {"name": "geocode_location", "arguments": {"location": "Tallahassee"}},
            raise_on_error=False,
        )
        assert geocode.is_error is False
        assert geocode.structured_content is not None
        assert geocode.structured_content["location"] == "Tallahassee"


@pytest.mark.parametrize(
    "tool_name",
    ["get_hourly_weather", "get_daily_weather", "get_weather_alerts", "geocode_location"],
)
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


@pytest.mark.parametrize(
    "tool_name",
    ["get_hourly_weather", "get_daily_weather", "get_weather_alerts", "geocode_location"],
)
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
            "get_daily_weather",
            ToolError("Weather service unavailable"),
            "Weather service unavailable",
        ),
        (
            "get_weather_alerts",
            ToolError("Location not found"),
            "Location not found",
        ),
        (
            "get_weather_alerts",
            ToolError("Geocoding service unavailable"),
            "Geocoding service unavailable",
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
    if tool_name == "get_hourly_weather":
        kwargs = {"weather_error": error}
    elif tool_name == "get_daily_weather":
        kwargs = {"daily_error": error}
    elif tool_name == "get_weather_alerts":
        kwargs = {"alerts_error": error}
    else:
        kwargs = {"geocode_error": error}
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


@pytest.mark.parametrize(
    "tool_name",
    ["get_hourly_weather", "get_daily_weather", "get_weather_alerts", "geocode_location"],
)
async def test_validation_error_map_key_errors_to_internal_error(
    monkeypatch: pytest.MonkeyPatch, tool_name: str
) -> None:
    if tool_name == "get_hourly_weather":
        kwargs = {"weather_error": make_validation_error()}
    elif tool_name == "get_daily_weather":
        kwargs = {"daily_error": make_validation_error()}
    elif tool_name == "get_weather_alerts":
        kwargs = {"alerts_error": make_validation_error()}
    else:
        kwargs = {"geocode_error": make_validation_error()}
    app = build_app(monkeypatch, **kwargs)

    async with Client(app) as client:
        result = await client.call_tool(tool_name, {"location": "X"}, raise_on_error=False)

    assert result.is_error is True
    assert result.structured_content is not None
    assert result.structured_content["error"]["code"] == "internal_error"


@pytest.mark.parametrize(
    "tool_name",
    ["get_hourly_weather", "get_daily_weather", "get_weather_alerts", "geocode_location"],
)
async def test_unexpected_exception_generic_message(
    monkeypatch: pytest.MonkeyPatch, caplog, tool_name: str
) -> None:
    import logging

    caplog.set_level(logging.INFO, logger="mcp_weather")
    if tool_name == "get_hourly_weather":
        kwargs = {"weather_error": RuntimeError("SECRET_RUNTIME")}
        tool_logger = "mcp_weather.features.hourly_weather.tool"
    elif tool_name == "get_daily_weather":
        kwargs = {"daily_error": RuntimeError("SECRET_RUNTIME")}
        tool_logger = "mcp_weather.features.daily_weather.tool"
    elif tool_name == "get_weather_alerts":
        kwargs = {"alerts_error": RuntimeError("SECRET_RUNTIME")}
        tool_logger = "mcp_weather.features.weather_alerts.tool"
    else:
        kwargs = {"geocode_error": RuntimeError("SECRET_RUNTIME")}
        tool_logger = "mcp_weather.features.geocoding.tool"
    app = build_app(monkeypatch, **kwargs)

    async with Client(app) as client:
        caplog.clear()
        result = await client.call_tool(tool_name, {"location": "X"}, raise_on_error=False)

    assert result.is_error is True
    assert result.structured_content is not None
    error = result.structured_content["error"]
    assert error["code"] == "internal_error"
    assert "SECRET_RUNTIME" not in error["message"]
    assert error["message"].startswith("Tool ")
    assert "failed with an internal error" in error["message"]
    assert len(error["message"]) <= 500
    records = [record for record in caplog.records if record.name == tool_logger]
    assert records
    assert all("SECRET_RUNTIME" not in record.getMessage() for record in records)
    assert all("SECRET_RUNTIME" not in repr(record.__dict__) for record in records)
    assert all(getattr(record, "request_id", None) for record in records)


def test_compat_models_reexports_are_canonical() -> None:
    import mcp_weather.models as compat
    from mcp_weather.features.daily_weather import models as daily
    from mcp_weather.features.geocoding import models as geocoding
    from mcp_weather.features.hourly_weather import models as hourly
    from mcp_weather.features.weather_alerts import models as alerts
    from mcp_weather.location_data import LocationData as CanonicalLocationData
    from mcp_weather.shared import models as shared

    assert compat.CurrentConditions is hourly.CurrentConditions
    assert compat.ForecastRequest is hourly.ForecastRequest
    assert compat.HourlyForecast is hourly.HourlyForecast
    assert compat.WeatherRequest is hourly.WeatherRequest
    assert compat.WeatherResponse is hourly.WeatherResponse
    assert compat.DailyForecast is daily.DailyForecast
    assert compat.DailyWeatherRequest is daily.DailyWeatherRequest
    assert compat.DailyWeatherResponse is daily.DailyWeatherResponse
    assert compat.AlertCoverage is alerts.AlertCoverage
    assert compat.WeatherAlert is alerts.WeatherAlert
    assert compat.WeatherAlertsRequest is alerts.WeatherAlertsRequest
    assert compat.WeatherAlertsResponse is alerts.WeatherAlertsResponse
    assert compat.Coordinates is shared.Coordinates
    assert compat.LocationInfo is shared.LocationInfo
    assert compat.Measurement is shared.Measurement
    assert compat.WindData is shared.WindData
    assert compat.LocationData is CanonicalLocationData
    assert geocoding.GeocodingResponse.model_fields["coordinates"].annotation is shared.Coordinates
    assert daily.DailyForecast.model_fields["wind_direction"].annotation is shared.WindDirection
    assert issubclass(daily.DailyWeatherRequest, LocationRequest)
    assert (
        daily.DailyWeatherResponse.model_fields["daily_forecast"].annotation
        == list[daily.DailyForecast]
    )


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

    caplog.set_level(logging.DEBUG, logger="mcp_weather")
    app = build_app(monkeypatch, tool_discovery="dynamic")
    async with Client(app) as client:
        caplog.clear()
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
    outer_records = [
        record
        for record in caplog.records
        if record.name == "mcp_weather.shared.correlation"
        and "MCP tool call started" in record.getMessage()
    ]
    assert outer_records
    assert all(getattr(record, "request_id", None) == request_id for record in outer_records)


@pytest.mark.parametrize(
    "tool_name",
    ["get_hourly_weather", "get_daily_weather", "geocode_location"],
)
async def test_malformed_provider_maps_to_internal_error(
    monkeypatch: pytest.MonkeyPatch, tool_name: str
) -> None:
    error = MalformedProviderPayloadError("malformed")
    if tool_name == "get_hourly_weather":
        app = build_app(monkeypatch, weather_error=error)
    elif tool_name == "get_daily_weather":
        app = build_app(monkeypatch, daily_error=error)
    else:
        app = build_app(monkeypatch, geocode_error=error)
    arguments = {"location": "Tallahassee"}
    async with Client(app) as client:
        result = await client.call_tool(tool_name, arguments, raise_on_error=False)
    assert result.is_error is True
    assert result.structured_content is not None
    assert result.structured_content["error"]["code"] == "internal_error"


def test_daily_request_model_inherits_location_validation_and_bounds() -> None:
    from typing import get_args

    assert set(get_args(UnitChoice)) == {"metric", "imperial", "auto"}
    assert set(get_args(UnitSystem)) == {"metric", "imperial"}

    request = DailyWeatherRequest(location="  Tallahassee  ")
    assert isinstance(request, LocationRequest)
    assert request.location == "Tallahassee"
    assert request.days == 7
    assert request.units == "metric"

    with pytest.raises(ValidationError):
        DailyWeatherRequest(location="   ")
    for days in (0, 17, True, "7", 7.0):
        with pytest.raises(ValidationError):
            DailyWeatherRequest(location="Tallahassee", days=days)  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        DailyWeatherRequest(location="Tallahassee", units="kelvin")  # type: ignore[arg-type]


def test_daily_models_preserve_nulls_and_units() -> None:
    record = DailyForecast(
        date="2026-12-22",
        weather=None,
        weather_code=None,
        temperature_max=Measurement(value=None, unit="°F"),
        temperature_min=Measurement(value=None, unit="°F"),
        feels_like_max=Measurement(value=None, unit="°F"),
        feels_like_min=Measurement(value=None, unit="°F"),
        precipitation_probability_max=Measurement(value=None, unit="%"),
        precipitation_total=Measurement(value=None, unit="in"),
        wind_speed_max=Measurement(value=None, unit="mph"),
        wind_gusts_max=Measurement(value=None, unit="mph"),
        wind_direction=WindDirection(degrees=None, cardinal=None),
        sunrise=None,
        sunset=None,
        uv_index_max=Measurement(value=None, unit="UV index"),
    )
    response = DailyWeatherResponse(
        location="Tallahassee",
        country="United States",
        coordinates=Coordinates(latitude=30.4383, longitude=-84.2807),
        timezone="America/New_York",
        requested_days=7,
        unit_system="imperial",
        retrieved_at="2026-12-22T15:30:00Z",
        request_id="test-request-id",
        daily_forecast=[record],
    )
    dumped = response.model_dump()
    assert record.weather is None and record.weather_code is None
    assert record.temperature_max.value is None
    assert record.temperature_max.unit == "°F"
    assert record.precipitation_total.unit == "in"
    assert record.wind_speed_max.unit == "mph"
    assert record.wind_direction.degrees is None
    assert record.sunrise is None and record.sunset is None
    assert dumped["unit_system"] == "imperial"
    assert "current_source" not in dumped
    assert dumped["daily_forecast"][0]["temperature_max"]["value"] is None


@pytest.mark.parametrize(
    "arguments",
    [
        {"location": "Tallahassee", "days": 0},
        {"location": "Tallahassee", "days": 17},
        {"location": "Tallahassee", "days": True},
        {"location": "Tallahassee", "days": "7"},
        {"location": "Tallahassee", "days": 7.0},
        {"location": "Tallahassee", "units": "kelvin"},
    ],
)
async def test_daily_schema_rejects_invalid_horizon_or_units(
    monkeypatch: pytest.MonkeyPatch, arguments: dict[str, object]
) -> None:
    app = build_app(monkeypatch)
    async with Client(app) as client:
        result = await client.call_tool("get_daily_weather", arguments, raise_on_error=False)
    assert result.is_error is True
    assert result.structured_content is not None
    assert result.structured_content["error"]["code"] == "invalid_arguments"


async def test_daily_request_id_and_tool_logs(monkeypatch: pytest.MonkeyPatch, caplog) -> None:
    import logging

    caplog.set_level(logging.INFO, logger="mcp_weather")
    app = build_app(monkeypatch)
    async with Client(app) as client:
        caplog.clear()
        first = await client.call_tool("get_daily_weather", {"location": "Tallahassee"})
        first_records = [
            record
            for record in caplog.records
            if record.name == "mcp_weather.features.daily_weather.tool"
        ]
        caplog.clear()
        second = await client.call_tool("get_daily_weather", {"location": "Tallahassee"})
    assert first.structured_content is not None
    assert second.structured_content is not None
    assert first.structured_content["request_id"]
    assert first.structured_content["request_id"] != second.structured_content["request_id"]
    assert first_records
    assert all(
        getattr(record, "request_id", None) == first.structured_content["request_id"]
        for record in first_records
    )


async def test_dynamic_inner_daily_tool_logs_reuse_outer_request_id(
    monkeypatch: pytest.MonkeyPatch, caplog
) -> None:
    import logging

    caplog.set_level(logging.INFO, logger="mcp_weather")
    app = build_app(monkeypatch, tool_discovery="dynamic")
    async with Client(app) as client:
        caplog.clear()
        result = await client.call_tool(
            "call_tool",
            {"name": "get_daily_weather", "arguments": {"location": "Tallahassee"}},
        )
    assert result.structured_content is not None
    request_id = result.structured_content["request_id"]
    records = [
        record
        for record in caplog.records
        if record.name == "mcp_weather.features.daily_weather.tool"
    ]
    assert records
    assert all(getattr(record, "request_id", None) == request_id for record in records)


def test_alert_request_model_and_schema_exports() -> None:
    request = WeatherAlertsRequest(location="  Tallahassee  ")
    assert isinstance(request, LocationRequest)
    assert request.location == "Tallahassee"
    with pytest.raises(ValidationError):
        WeatherAlertsRequest(location="   ")

    assert AlertCoverage.model_fields["provider"].is_required() is False
    assert AlertCoverage.model_fields["scope"].is_required() is False
    coverage = AlertCoverage(supported=True)
    assert coverage.provider == "NWS"
    assert coverage.scope == ALERT_COVERAGE_SCOPE
    assert coverage.scope == (
        "US National Weather Service active alerts by point (county and forecast zones); "
        "not exhaustive of all official products"
    )
    assert coverage.office is None
    assert coverage.forecast_zone is None
    assert coverage.county is None
    with pytest.raises(ValidationError):
        AlertCoverage(supported=True, provider="OTHER")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        AlertCoverage(supported=True, scope="other")  # type: ignore[arg-type]

    alert = sample_alert()
    assert alert.id == "alert-1"
    assert alert.instruction == "Official provider instructions."
    assert alert.ends != alert.expires
    response = sample_alerts_response(request_id="test-id")
    assert response.provider == "NWS"
    assert response.status == "success"
    assert response.alerts is not None
    assert response.coverage.supported is True
    assert "data_source" not in response.model_dump()
    assert "current_source" not in response.model_dump()


@pytest.mark.parametrize("status", ["unavailable", "unsupported"])
async def test_alert_typed_failure_statuses_are_successful_tool_results(
    monkeypatch: pytest.MonkeyPatch, status: str
) -> None:
    response = sample_alerts_response(status=status)
    app = build_app(monkeypatch, alerts_response=response)

    async with Client(app) as client:
        result = await client.call_tool(
            "get_weather_alerts", {"location": "Tallahassee"}, raise_on_error=False
        )

    assert result.is_error is False
    assert result.structured_content is not None
    assert result.structured_content["status"] == status
    assert result.structured_content["alerts"] is None
    assert result.structured_content["request_id"]
    schema = None
    async with Client(build_app(monkeypatch)) as client:
        tools = {tool.name: tool for tool in await client.list_tools()}
        schema = tools["get_weather_alerts"].output_schema
    assert schema is not None
    validate(result.structured_content, schema)


async def test_alert_unavailable_does_not_affect_hourly_forecast(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    unavailable = sample_alerts_response(status="unavailable")
    app = build_app(monkeypatch, alerts_response=unavailable)

    async with Client(app) as client:
        alert_result = await client.call_tool(
            "get_weather_alerts", {"location": "Tallahassee"}, raise_on_error=False
        )
        hourly = await client.call_tool(
            "get_hourly_weather", {"location": "Tallahassee"}, raise_on_error=False
        )

    assert alert_result.is_error is False
    assert alert_result.structured_content is not None
    assert alert_result.structured_content["status"] == "unavailable"
    assert alert_result.structured_content["alerts"] is None
    assert hourly.is_error is False
    assert hourly.structured_content is not None
    assert hourly.structured_content["location"] == "Tallahassee"
    assert hourly.structured_content["request_id"]


async def test_alert_request_id_and_tool_logs(monkeypatch: pytest.MonkeyPatch, caplog) -> None:
    import logging

    caplog.set_level(logging.INFO, logger="mcp_weather")
    app = build_app(monkeypatch)
    async with Client(app) as client:
        caplog.clear()
        first = await client.call_tool("get_weather_alerts", {"location": "Tallahassee"})
        first_records = [
            record
            for record in caplog.records
            if record.name == "mcp_weather.features.weather_alerts.tool"
        ]
        caplog.clear()
        second = await client.call_tool("get_weather_alerts", {"location": "Tallahassee"})
    assert first.structured_content is not None
    assert second.structured_content is not None
    assert first.structured_content["request_id"]
    assert first.structured_content["request_id"] != second.structured_content["request_id"]
    assert first_records
    assert all(
        getattr(record, "request_id", None) == first.structured_content["request_id"]
        for record in first_records
    )


async def test_dynamic_inner_alert_tool_logs_reuse_outer_request_id(
    monkeypatch: pytest.MonkeyPatch, caplog
) -> None:
    import logging

    caplog.set_level(logging.INFO, logger="mcp_weather")
    app = build_app(monkeypatch, tool_discovery="dynamic")
    async with Client(app) as client:
        caplog.clear()
        result = await client.call_tool(
            "call_tool",
            {"name": "get_weather_alerts", "arguments": {"location": "Tallahassee"}},
        )
    assert result.structured_content is not None
    request_id = result.structured_content["request_id"]
    records = [
        record
        for record in caplog.records
        if record.name == "mcp_weather.features.weather_alerts.tool"
    ]
    assert records
    assert all(getattr(record, "request_id", None) == request_id for record in records)


async def test_alert_tool_error_logs_are_sanitized(monkeypatch: pytest.MonkeyPatch, caplog) -> None:
    import logging

    caplog.set_level(logging.INFO, logger="mcp_weather")
    app = build_app(monkeypatch, alerts_error=RuntimeError("SECRET_ALERT_TOOL_RUNTIME"))
    async with Client(app) as client:
        caplog.clear()
        result = await client.call_tool(
            "get_weather_alerts", {"location": "X"}, raise_on_error=False
        )
    assert result.is_error is True
    assert result.structured_content is not None
    assert result.structured_content["error"]["code"] == "internal_error"
    assert "SECRET_ALERT_TOOL_RUNTIME" not in result.structured_content["error"]["message"]
    records = [
        record
        for record in caplog.records
        if record.name == "mcp_weather.features.weather_alerts.tool"
    ]
    assert records
    assert all("SECRET_ALERT_TOOL_RUNTIME" not in record.getMessage() for record in records)
    assert all("SECRET_ALERT_TOOL_RUNTIME" not in repr(record.__dict__) for record in records)
    assert all(getattr(record, "request_id", None) for record in records)


def test_server_installs_request_correlation_middleware() -> None:
    from mcp_weather.config import AppConfig
    from mcp_weather.server import WeatherMCPServer, WeatherMCPService
    from mcp_weather.shared.correlation import RequestCorrelationMiddleware

    config = AppConfig()
    server = WeatherMCPServer(config.server, WeatherMCPService(config))
    middleware = server.create_middleware()
    assert any(isinstance(item, RequestCorrelationMiddleware) for item in middleware)
