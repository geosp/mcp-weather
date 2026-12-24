import json
import logging
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from key_value.aio.stores.null import NullStore

import mcp_weather.weather_service as weather_service_module
from mcp_weather.config import WeatherAPIConfig
from mcp_weather.location_data import LocationData
from mcp_weather.models import (
    CurrentConditions,
    DailyForecast,
    DailyWeatherResponse,
    HourlyForecast,
)
from mcp_weather.shared.correlation import request_context
from mcp_weather.shared.http_utils import MalformedProviderPayloadError
from mcp_weather.shared.time_utils import (
    current_age_seconds,
    next_local_hour_boundary,
)
from mcp_weather.shared.units import normalize_country_code, resolve_unit_system
from mcp_weather.weather_service import WeatherService

NOW_1030_EST = datetime(2026, 12, 22, 15, 30, tzinfo=UTC)
TZ_NY = ZoneInfo("America/New_York")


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
    def __init__(self, status: int = 200, payload: dict | None = None, raw: bytes | None = None):
        self.status = status
        self._payload = payload if payload is not None else {}
        self.content = FakeContent(raw if raw is not None else json.dumps(self._payload).encode())


class FakeResponseContext:
    def __init__(self, response: FakeResponse) -> None:
        self._response = response

    async def __aenter__(self) -> FakeResponse:
        return self._response

    async def __aexit__(self, *args: object) -> bool:
        return False


class FakeSession:
    def __init__(self, payload: dict | None = None, status: int = 200, raw: bytes | None = None):
        self.payload = payload if payload is not None else provider_payload()
        self.status = status
        self.raw = raw
        self.calls: list[dict[str, object]] = []

    async def __aenter__(self) -> "FakeSession":
        return self

    async def __aexit__(self, *args: object) -> bool:
        return False

    def get(self, url: str, *, params: dict[str, object] | None = None, **kwargs: object):
        self.calls.append({"url": url, "params": params or {}, **kwargs})
        return FakeResponseContext(FakeResponse(self.status, self.payload, self.raw))


def make_service(clock=None) -> WeatherService:
    return WeatherService(WeatherAPIConfig(), NullStore(), clock=clock or (lambda: NOW_1030_EST))


def unit_metadata(system: str = "metric") -> dict[str, dict[str, str]]:
    if system == "imperial":
        raw = {
            "temperature_2m": "°F",
            "apparent_temperature": "°F",
            "relative_humidity_2m": "%",
            "precipitation_probability": "%",
            "precipitation": "inch",
            "rain": "inch",
            "showers": "inch",
            "snowfall": "inch",
            "snow_depth": "ft",
            "wind_speed_10m": "mp/h",
            "wind_gusts_10m": "mp/h",
            "wind_direction_10m": "°",
            "cloud_cover": "%",
            "uv_index": "",
        }
    else:
        raw = {
            "temperature_2m": "°C",
            "apparent_temperature": "°C",
            "relative_humidity_2m": "%",
            "precipitation_probability": "%",
            "precipitation": "mm",
            "rain": "mm",
            "showers": "mm",
            "snowfall": "cm",
            "snow_depth": "m",
            "wind_speed_10m": "km/h",
            "wind_gusts_10m": "km/h",
            "wind_direction_10m": "°",
            "cloud_cover": "%",
            "uv_index": "",
        }
    current_keys = {
        "temperature_2m",
        "apparent_temperature",
        "relative_humidity_2m",
        "precipitation",
        "rain",
        "showers",
        "snowfall",
        "wind_speed_10m",
        "wind_gusts_10m",
        "wind_direction_10m",
        "cloud_cover",
        "uv_index",
    }
    hourly_keys = current_keys - {"cloud_cover"} | {
        "cloud_cover",
        "precipitation_probability",
        "snow_depth",
    }
    raw["weather_code"] = "wmo code"
    raw["cloud_cover"] = "%"
    raw["uv_index"] = ""
    return {
        "current_units": {
            k: v for k, v in raw.items() if k in current_keys or k in {"cloud_cover", "uv_index"}
        },
        "hourly_units": {
            k: v for k, v in raw.items() if k in hourly_keys or k in {"cloud_cover", "uv_index"}
        },
    }


def hourly_epochs(start_utc: datetime, count: int = 13) -> list[int]:
    return [int((start_utc + timedelta(hours=i)).timestamp()) for i in range(count)]


def provider_payload(
    *,
    timezone: str = "America/New_York",
    unit_system: str = "metric",
    start_utc: datetime = datetime(2026, 12, 22, 15, 0, tzinfo=UTC),
    count: int = 13,
    current_epoch: int | None = int(NOW_1030_EST.timestamp()),
    current_code: int | None = 2,
    current_weather_overrides: dict[str, object] | None = None,
    hourly_overrides: dict[str, object] | None = None,
) -> dict[str, object]:
    metadata = unit_metadata(unit_system)
    epochs = hourly_epochs(start_utc, count)
    current: dict[str, object] = {
        "time": current_epoch,
        "temperature_2m": 22.5,
        "apparent_temperature": 21.8,
        "relative_humidity_2m": 65,
        "precipitation": 0.0,
        "weather_code": current_code,
        "wind_speed_10m": 15.3,
        "wind_gusts_10m": 25.0,
        "wind_direction_10m": 245.0,
        "cloud_cover": 40,
        "uv_index": 3.2,
        "is_day": 1,
        "rain": 0.0,
        "showers": 0.0,
        "snowfall": 0.0,
    }
    if current_weather_overrides:
        for key, value in current_weather_overrides.items():
            if value is None:
                current.pop(key, None)
            else:
                current[key] = value
    hourly: dict[str, list[object]] = {
        "time": epochs,
        "temperature_2m": [23.0 + i for i in range(count)],
        "apparent_temperature": [22.0 + i for i in range(count)],
        "relative_humidity_2m": [60 + i for i in range(count)],
        "precipitation_probability": [20 + i for i in range(count)],
        "precipitation": [0.1 * i for i in range(count)],
        "rain": [0.05 * i for i in range(count)],
        "showers": [0.02 * i for i in range(count)],
        "snowfall": [0.0 for _ in range(count)],
        "snow_depth": [0.0 for _ in range(count)],
        "weather_code": [2 if i == 0 else 0 for i in range(count)],
        "wind_speed_10m": [12.5 + i for i in range(count)],
        "wind_gusts_10m": [20.0 + i for i in range(count)],
        "wind_direction_10m": [180.0 + i for i in range(count)],
        "cloud_cover": [30 + i for i in range(count)],
        "uv_index": [1.0 + i * 0.5 for i in range(count)],
        "is_day": [1 for _ in range(count)],
    }
    if hourly_overrides:
        for key, value in hourly_overrides.items():
            hourly[key] = value  # type: ignore[assignment]
    return {
        "timezone": timezone,
        "utc_offset_seconds": -18000 if timezone == "America/New_York" else 0,
        "current": current,
        "hourly": hourly,
        **metadata,
    }


def daily_unit_metadata(system: str = "metric") -> dict[str, dict[str, str]]:
    if system == "imperial":
        temperature, precipitation, wind = "°F", "inch", "mp/h"
    else:
        temperature, precipitation, wind = "°C", "mm", "km/h"
    return {
        "daily_units": {
            "time": "unixtime",
            "weather_code": "wmo code",
            "temperature_2m_max": temperature,
            "temperature_2m_min": temperature,
            "apparent_temperature_max": temperature,
            "apparent_temperature_min": temperature,
            "precipitation_sum": precipitation,
            "precipitation_probability_max": "%",
            "wind_speed_10m_max": wind,
            "wind_gusts_10m_max": wind,
            "wind_direction_10m_dominant": "°",
            "sunrise": "unixtime",
            "sunset": "unixtime",
            "uv_index_max": "",
        }
    }


def daily_provider_payload(
    *,
    timezone: str = "America/New_York",
    unit_system: str = "metric",
    count: int = 7,
    start_date: date = date(2026, 12, 22),
    utc_offset_seconds: int = -18000,
    sunrise_utc: datetime | None = None,
    sunset_utc: datetime | None = None,
    daily_overrides: dict[str, object] | None = None,
) -> dict[str, object]:
    base_utc = datetime(start_date.year, start_date.month, start_date.day, tzinfo=UTC)
    epochs = [
        int((base_utc + timedelta(days=i)).timestamp()) - utc_offset_seconds for i in range(count)
    ]
    sunrise_base = sunrise_utc or datetime(2026, 12, 22, 12, 30, tzinfo=UTC)
    sunset_base = sunset_utc or datetime(2026, 12, 22, 22, 45, tzinfo=UTC)
    daily: dict[str, object] = {
        "time": epochs,
        "weather_code": [2 if i == 0 else 0 for i in range(count)],
        "temperature_2m_max": [24.0 + i for i in range(count)],
        "temperature_2m_min": [14.0 + i for i in range(count)],
        "apparent_temperature_max": [23.5 + i for i in range(count)],
        "apparent_temperature_min": [13.0 + i for i in range(count)],
        "precipitation_sum": [0.4 * i for i in range(count)],
        "precipitation_probability_max": [20 + i for i in range(count)],
        "wind_speed_10m_max": [18.0 + i for i in range(count)],
        "wind_gusts_10m_max": [30.0 + i for i in range(count)],
        "wind_direction_10m_dominant": [245.0 + i for i in range(count)],
        "sunrise": [int(sunrise_base.timestamp()) + i * 86400 for i in range(count)],
        "sunset": [int(sunset_base.timestamp()) + i * 86400 for i in range(count)],
        "uv_index_max": [4.5 + i for i in range(count)],
    }
    if daily_overrides:
        for key, value in daily_overrides.items():
            daily[key] = value
    return {
        "timezone": timezone,
        "utc_offset_seconds": utc_offset_seconds,
        "daily": daily,
        **daily_unit_metadata(unit_system),
    }


def location_data(
    *,
    country: str = "United States",
    country_code: str | None = "US",
    timezone: str = "America/New_York",
) -> LocationData:
    return LocationData(
        latitude=30.4383,
        longitude=-84.2807,
        name="Tallahassee",
        country=country,
        country_code=country_code,
        timezone=timezone,
    )


def wire_weather(
    monkeypatch: pytest.MonkeyPatch,
    service: WeatherService,
    payload: dict[str, object] | None = None,
    *,
    location: LocationData | None = None,
    raw: bytes | None = None,
    status: int = 200,
    geocode_calls: list[str] | None = None,
):
    session = FakeSession(payload=payload, raw=raw, status=status)

    async def fake_get_location(current_session, location_name, *, use_cache: bool = True):
        if geocode_calls is not None:
            geocode_calls.append(location_name)
        return location or location_data()

    monkeypatch.setattr(service.geocoding_service, "get_location_coordinates", fake_get_location)
    monkeypatch.setattr(weather_service_module, "ClientSession", lambda s=session: s)
    return session


def test_validate_location_strips_and_accepts_text() -> None:
    assert make_service()._validate_location("  Tallahassee, FL  ") == "Tallahassee, FL"


def test_validate_location_rejects_empty_text() -> None:
    with pytest.raises(ValueError, match="empty"):
        make_service()._validate_location("   ")


def test_validate_location_rejects_long_text() -> None:
    with pytest.raises(ValueError, match="too long"):
        make_service()._validate_location("x" * 101)


def test_format_weather_code_maps_known_unknown_missing() -> None:
    service = make_service()
    assert service._format_weather_code(2) == "Partly cloudy"
    assert service._format_weather_code(56) == "Light freezing drizzle"
    assert service._format_weather_code(57) == "Dense freezing drizzle"
    assert service._format_weather_code(66) == "Light freezing rain"
    assert service._format_weather_code(67) == "Heavy freezing rain"
    assert service._format_weather_code(97) == "Heavy thunderstorm"
    assert service._format_weather_code(999) == "Unknown (999)"
    assert service._format_weather_code(None) is None


async def test_get_weather_rolls_forward_from_1030(monkeypatch) -> None:
    service = make_service()
    session = wire_weather(monkeypatch, service)

    response = await service.get_weather("Tallahassee")

    assert response.timezone == "America/New_York"
    assert response.unit_system == "metric"
    assert response.requested_hours == 12
    assert response.retrieved_at == "2026-12-22T15:30:00Z"
    assert response.current_age_seconds == 0
    assert response.request_id
    assert response.current_source == "Open-Meteo model estimate (not a station observation)"
    assert response.forecast_source == "Open-Meteo model forecast"
    assert [item.time for item in response.hourly_forecast][0] == "2026-12-22T11:00:00-05:00"
    assert response.hourly_forecast[-1].time == "2026-12-22T22:00:00-05:00"
    assert len(response.hourly_forecast) == 12
    params = session.calls[0]["params"]
    assert isinstance(params, dict)
    assert params["forecast_hours"] == 14
    assert params["timeformat"] == "unixtime"
    assert params["timezone"] == "America/New_York"


async def test_get_weather_on_the_hour_includes_current_boundary(monkeypatch) -> None:
    exact = datetime(2026, 12, 22, 15, 0, tzinfo=UTC)  # 10:00 EST
    service = make_service(clock=lambda: exact)
    wire_weather(monkeypatch, service, provider_payload(current_epoch=int(exact.timestamp())))

    response = await service.get_weather("Tallahassee")

    assert response.hourly_forecast[0].time == "2026-12-22T10:00:00-05:00"
    assert len(response.hourly_forecast) == 12


async def test_get_weather_late_night_crosses_next_local_date(monkeypatch) -> None:
    late = datetime(2026, 12, 23, 4, 30, tzinfo=UTC)  # 23:30 EST Dec 22
    service = make_service(clock=lambda: late)
    start = datetime(2026, 12, 23, 4, 0, tzinfo=UTC)  # 23:00 EST
    wire_weather(
        monkeypatch,
        service,
        provider_payload(
            start_utc=start,
            current_epoch=int(late.timestamp()),
            current_weather_overrides={"time": int(late.timestamp())},
        ),
    )

    response = await service.get_weather("Tallahassee")

    assert response.hourly_forecast[0].time == "2026-12-23T00:00:00-05:00"
    assert len(response.hourly_forecast) == 12


async def test_dst_spring_forward_next_boundary_and_offsets() -> None:
    spring_now = datetime(2026, 3, 8, 6, 30, tzinfo=UTC)  # 01:30 EST
    boundary = next_local_hour_boundary(spring_now, TZ_NY)
    assert boundary == datetime(2026, 3, 8, 7, 0, tzinfo=UTC)  # 03:00 EDT
    assert boundary.astimezone(TZ_NY).isoformat() == "2026-03-08T03:00:00-04:00"

    service = make_service(clock=lambda: spring_now)
    payload = provider_payload(
        start_utc=datetime(2026, 3, 8, 6, 0, tzinfo=UTC),
        timezone="America/New_York",
        current_epoch=int(spring_now.timestamp()),
        current_weather_overrides={"time": int(spring_now.timestamp())},
    )
    session = FakeSession(payload=payload)

    async def fake_get_location(current_session, location_name, *, use_cache: bool = True):
        return location_data()

    service.geocoding_service.get_location_coordinates = fake_get_location  # type: ignore[method-assign]
    import mcp_weather.weather_service as module

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(module, "ClientSession", lambda: session)
    try:
        response = await service.get_weather("Tallahassee")
    finally:
        monkeypatch.undo()
    assert response.hourly_forecast[0].time == "2026-03-08T03:00:00-04:00"


def test_dst_fall_back_boundary_uses_repeated_hour_correctly() -> None:
    fall_now = datetime(2026, 11, 1, 5, 30, tzinfo=UTC)  # 01:30 EDT
    boundary = next_local_hour_boundary(fall_now, TZ_NY)
    assert boundary == datetime(2026, 11, 1, 6, 0, tzinfo=UTC)  # 01:00 EST
    assert boundary.astimezone(TZ_NY).isoformat() == "2026-11-01T01:00:00-05:00"

    fall_exact = datetime(2026, 11, 1, 6, 0, tzinfo=UTC)  # 01:00 EST exactly
    assert next_local_hour_boundary(fall_exact, TZ_NY) == fall_exact


def test_fractional_timezone_boundary_conversion() -> None:
    kolkata = ZoneInfo("Asia/Kolkata")
    now = datetime(2026, 12, 22, 5, 0, tzinfo=UTC)  # 10:30 IST
    boundary = next_local_hour_boundary(now, kolkata)
    assert boundary == datetime(2026, 12, 22, 5, 30, tzinfo=UTC)  # 11:00 IST
    assert boundary.astimezone(kolkata).isoformat() == "2026-12-22T11:00:00+05:30"


async def test_short_arrays_null_and_empty_time_is_valid(monkeypatch) -> None:
    service = make_service()
    tz = TZ_NY
    boundary = next_local_hour_boundary(NOW_1030_EST, tz)
    hourly_data = {
        "time": [int(datetime(2026, 12, 22, 16, 0, tzinfo=UTC).timestamp())],
        "temperature_2m": [],
        "wind_direction_10m": [],
    }
    forecast = service._build_hourly_forecast(hourly_data, tz, boundary, 12, "metric")
    assert len(forecast) == 1
    assert forecast[0].temperature.value is None
    assert forecast[0].wind_direction.degrees is None
    assert forecast[0].wind_direction.cardinal is None
    assert forecast[0].weather_code is None
    assert forecast[0].weather is None
    assert forecast[0].time == "2026-12-22T11:00:00-05:00"

    empty = service._build_hourly_forecast({"time": []}, tz, boundary, 12, "metric")
    assert empty == []


@pytest.mark.parametrize(
    "hourly_data",
    [
        {},
        {"time": "not-a-list"},
        {"time": ["bad-epoch"]},
        {"time": [True]},
        {"time": [1, 1]},
        {"time": [2, 1]},
        {"time": [], "temperature_2m": "not-a-list"},
        {"time": [1], "wind_direction_10m": "bad"},
    ],
)
def test_malformed_hourly_core_raises(hourly_data: dict[str, object]) -> None:
    service = make_service()
    with pytest.raises(MalformedProviderPayloadError):
        service._build_hourly_forecast(
            hourly_data, TZ_NY, datetime(2026, 1, 1, 0, 0, tzinfo=UTC), 12, "metric"
        )


async def test_malformed_top_level_current_hourly_fail(monkeypatch) -> None:
    service = make_service()
    for payload in [
        [],
        {"timezone": "UTC", "hourly": {"time": []}},
        {"timezone": "UTC", "current": []},
        {"timezone": "UTC", "current": {}, "hourly": []},
    ]:
        wire_weather(monkeypatch, service, payload)  # type: ignore[arg-type]
        with pytest.raises(MalformedProviderPayloadError):
            await service.get_weather("Tallahassee")


async def test_unit_mismatch_raises_malformed(monkeypatch) -> None:
    service = make_service()
    payload = provider_payload()
    payload["hourly_units"] = {**payload["hourly_units"], "temperature_2m": "°F"}  # type: ignore[dict-item]
    wire_weather(monkeypatch, service, payload)

    with pytest.raises(MalformedProviderPayloadError):
        await service.get_weather("Tallahassee")


async def test_units_auto_us_imperial_and_non_us_metric(monkeypatch) -> None:
    us_service = make_service()
    us_payload = provider_payload(unit_system="imperial")
    session = wire_weather(
        monkeypatch, us_service, us_payload, location=location_data(country_code="US")
    )
    response = await us_service.get_weather("Tallahassee", units="auto")
    assert response.unit_system == "imperial"
    assert response.current_conditions.temperature.unit == "°F"
    assert response.current_conditions.wind.unit == "mph"
    assert response.hourly_forecast[0].wind_speed.unit == "mph"
    assert session.calls[0]["params"]["temperature_unit"] == "fahrenheit"  # type: ignore[index]

    fr_service = make_service()
    fr_payload = provider_payload(unit_system="metric", timezone="Europe/Paris")
    wire_weather(
        monkeypatch,
        fr_service,
        fr_payload,
        location=location_data(country="France", country_code="fr", timezone="Europe/Paris"),
    )
    fr_response = await fr_service.get_weather("Paris", units="auto")
    assert fr_response.unit_system == "metric"
    assert fr_response.current_conditions.temperature.unit == "°C"


def test_country_code_and_legacy_auto_resolution() -> None:
    assert normalize_country_code(" us ") == "US"
    assert normalize_country_code("usa") is None
    assert normalize_country_code(None) is None
    assert resolve_unit_system("auto", country_code="us") == "imperial"
    assert resolve_unit_system("auto", country="United States") == "imperial"
    assert resolve_unit_system("auto", country="United States of America") == "imperial"
    assert resolve_unit_system("auto", country="USA") == "imperial"
    assert resolve_unit_system("auto", country_code="FR", country="France") == "metric"
    assert resolve_unit_system("auto") == "metric"
    assert resolve_unit_system("auto", None, "") == "metric"
    assert resolve_unit_system("metric", country_code="US") == "metric"


async def test_unknown_weather_code_missing_values_and_is_day(monkeypatch) -> None:
    service = make_service()
    payload = provider_payload(
        start_utc=datetime(2026, 12, 22, 16, 0, tzinfo=UTC),
        current_code=999,
        current_weather_overrides={
            "wind_direction_10m": None,
            "wind_gusts_10m": None,
        },
        hourly_overrides={
            "weather_code": [999, None, 0],
            "wind_direction_10m": [None, 90, 180],
            "is_day": [0, 1, None],
        },
    )
    wire_weather(monkeypatch, service, payload)
    response = await service.get_weather("Tallahassee")
    assert response.current_conditions.weather_code == 999
    assert response.current_conditions.weather == "Unknown (999)"
    assert response.current_conditions.wind.direction_degrees is None
    assert response.current_conditions.wind.direction is None
    assert response.current_conditions.wind.gust_speed is None
    assert response.current_conditions.is_day is True
    first, second = response.hourly_forecast[0], response.hourly_forecast[1]
    assert first.weather == "Unknown (999)" and first.weather_code == 999
    assert second.weather is None and second.weather_code is None
    assert first.wind_direction.degrees is None and first.wind_direction.cardinal is None
    assert first.is_day is False and second.is_day is True


async def test_missing_current_time_null_and_wrong_type_malformed(monkeypatch) -> None:
    service = make_service()
    payload = provider_payload(current_epoch=None)
    wire_weather(monkeypatch, service, payload)
    response = await service.get_weather("Tallahassee")
    assert response.current_conditions.time is None
    assert response.current_age_seconds is None

    bad = provider_payload(current_weather_overrides={"time": "2024-01-01T00:00:00"})
    wire_weather(monkeypatch, service, bad)
    with pytest.raises(MalformedProviderPayloadError):
        await service.get_weather("Tallahassee")


async def test_future_current_time_age_is_null(monkeypatch) -> None:
    service = make_service()
    future_epoch = int((NOW_1030_EST + timedelta(minutes=5)).timestamp())
    payload = provider_payload(current_epoch=future_epoch)
    wire_weather(monkeypatch, service, payload)
    response = await service.get_weather("Tallahassee")
    assert response.current_age_seconds is None


def test_current_age_fractional_floor_and_formula() -> None:
    retrieved = datetime(2026, 1, 1, 12, 0, 0, 900000, tzinfo=UTC)
    current = datetime(2026, 1, 1, 11, 0, 0, 250000, tzinfo=UTC)
    assert current_age_seconds(retrieved, current) == 3600
    assert current_age_seconds(retrieved, None) is None
    assert current_age_seconds(retrieved, retrieved + timedelta(seconds=1)) is None
    assert current_age_seconds(retrieved, retrieved) == 0


async def test_legacy_timezone_auto_requests_auto_and_uses_response_timezone(monkeypatch) -> None:
    service = make_service()
    session = wire_weather(
        monkeypatch,
        service,
        provider_payload(timezone="America/New_York"),
        location=location_data(country="United States", country_code="US", timezone="auto"),
    )
    response = await service.get_weather("Tallahassee")
    assert session.calls[0]["params"]["timezone"] == "auto"  # type: ignore[index]
    assert response.timezone == "America/New_York"
    assert response.hourly_forecast[0].time.endswith("-05:00")


async def test_direct_service_request_id_and_correlated_logs(monkeypatch, caplog) -> None:
    caplog.set_level(logging.INFO, logger="mcp_weather")
    service = make_service()
    wire_weather(monkeypatch, service)

    response = await service.get_weather("Tallahassee")
    records = [
        r
        for r in caplog.records
        if r.name == "mcp_weather.weather_service" and getattr(r, "request_id", None) is not None
    ]
    assert records
    assert all(getattr(r, "request_id", None) == response.request_id for r in records)
    assert all(getattr(r, "request_id", None) for r in records)
    assert response.request_id


async def test_weather_service_preserves_raw_metadata_validation_for_nonconverted(
    monkeypatch,
) -> None:
    service = make_service()
    payload = provider_payload()
    payload["current_units"]["cloud_cover"] = "ratio"  # type: ignore[index]
    wire_weather(monkeypatch, service, payload)
    with pytest.raises(MalformedProviderPayloadError):
        await service.get_weather("Tallahassee")


async def test_build_current_conditions_reads_api_fields() -> None:
    service = make_service()
    conditions = service._build_current_conditions(
        {
            "temperature_2m": 22.5,
            "apparent_temperature": 21.8,
            "relative_humidity_2m": 65,
            "precipitation": 0.0,
            "precipitation_probability": 0,
            "weather_code": 2,
            "wind_speed_10m": 15.3,
            "wind_gusts_10m": 25.0,
            "wind_direction_10m": 245.0,
            "cloud_cover": 40,
            "uv_index": 3.2,
            "is_day": 1,
            "rain": 0.0,
            "showers": 0.0,
            "snowfall": 0.0,
            "time": int(NOW_1030_EST.timestamp()),
        },
        TZ_NY,
        "metric",
    )
    assert isinstance(conditions, CurrentConditions)
    assert conditions.temperature.value == 22.5
    assert conditions.temperature.unit == "°C"
    assert conditions.humidity.value == 65
    assert conditions.wind.speed == 15.3
    assert conditions.wind.gust_speed == 25.0
    assert conditions.wind.direction == "WSW"
    assert conditions.weather == "Partly cloudy"
    assert conditions.weather_code == 2
    assert conditions.time == "2026-12-22T10:30:00-05:00"
    assert conditions.is_day is True


async def test_build_hourly_forecast_reads_api_arrays() -> None:
    service = make_service()
    epochs = hourly_epochs(datetime(2026, 12, 22, 16, 0, tzinfo=UTC), 2)  # 11:00,12:00 EST
    forecast = service._build_hourly_forecast(
        {
            "time": epochs,
            "temperature_2m": [23.0, 24.0],
            "apparent_temperature": [22.0, 23.0],
            "relative_humidity_2m": [60, 61],
            "precipitation_probability": [20, 10],
            "precipitation": [0.1, 0.0],
            "rain": [0.05, 0.0],
            "showers": [0.02, 0.0],
            "snowfall": [0.0, 0.0],
            "snow_depth": [0.0, 0.0],
            "weather_code": [2, 0],
            "wind_speed_10m": [12.5, 10.0],
            "wind_gusts_10m": [20.0, 18.0],
            "wind_direction_10m": [245.0, 180.0],
            "cloud_cover": [30, 20],
            "uv_index": [1.0, 2.0],
            "is_day": [1, 1],
        },
        TZ_NY,
        datetime(2026, 12, 22, 16, 0, tzinfo=UTC),
        12,
        "metric",
    )
    assert len(forecast) == 2
    assert isinstance(forecast[0], HourlyForecast)
    assert forecast[0].time == "2026-12-22T11:00:00-05:00"
    assert forecast[0].temperature.value == 23.0
    assert forecast[0].precipitation_probability.value == 20
    assert forecast[0].weather == "Partly cloudy"
    assert forecast[1].weather == "Clear sky"
    assert forecast[0].wind_direction.cardinal == "WSW"
    assert forecast[0].is_day is True


def test_build_hourly_forecast_empty_dict_now_fails() -> None:
    with pytest.raises(MalformedProviderPayloadError):
        make_service()._build_hourly_forecast(
            {}, TZ_NY, datetime(2026, 1, 1, tzinfo=UTC), 12, "metric"
        )


async def test_dst_fall_back_service_serializes_repeated_hour(monkeypatch) -> None:
    now = datetime(2026, 11, 1, 4, 30, tzinfo=UTC)  # 00:30 EDT
    service = make_service(clock=lambda: now)
    payload = provider_payload(
        start_utc=datetime(2026, 11, 1, 4, 0, tzinfo=UTC),
        timezone="America/New_York",
        current_epoch=int(now.timestamp()),
        current_weather_overrides={"time": int(now.timestamp())},
    )
    wire_weather(monkeypatch, service, payload)
    response = await service.get_weather("Tallahassee")
    times = [item.time for item in response.hourly_forecast]
    assert len(times) == 12
    assert times[0] == "2026-11-01T01:00:00-04:00"
    assert times[1] == "2026-11-01T01:00:00-05:00"
    assert len(set(times)) == 12


async def test_dst_spring_forward_service_exact_count_and_offset(monkeypatch) -> None:
    now = datetime(2026, 3, 8, 6, 30, tzinfo=UTC)  # 01:30 EST
    service = make_service(clock=lambda: now)
    payload = provider_payload(
        start_utc=datetime(2026, 3, 8, 6, 0, tzinfo=UTC),
        timezone="America/New_York",
        current_epoch=int(now.timestamp()),
        current_weather_overrides={"time": int(now.timestamp())},
    )
    wire_weather(monkeypatch, service, payload)
    response = await service.get_weather("Tallahassee")
    times = [item.time for item in response.hourly_forecast]
    assert len(times) == 12
    assert times[0] == "2026-03-08T03:00:00-04:00"
    assert all(time.endswith("-04:00") for time in times)


async def test_fractional_offset_service_serializes_ist_offset(monkeypatch) -> None:
    now = datetime(2026, 12, 22, 5, 0, tzinfo=UTC)  # 10:30 IST
    service = make_service(clock=lambda: now)
    payload = provider_payload(
        start_utc=datetime(2026, 12, 22, 4, 30, tzinfo=UTC),
        timezone="Asia/Kolkata",
        current_epoch=int(now.timestamp()),
        current_weather_overrides={"time": int(now.timestamp())},
    )
    wire_weather(
        monkeypatch,
        service,
        payload,
        location=location_data(country_code="IN", country="India", timezone="Asia/Kolkata"),
    )
    response = await service.get_weather("Kolkata")
    times = [item.time for item in response.hourly_forecast]
    assert len(times) == 12
    assert times[0] == "2026-12-22T11:00:00+05:30"
    assert response.current_conditions.time == "2026-12-22T10:30:00+05:30"


async def test_request_crossing_hour_keeps_first_upcoming_hour(monkeypatch) -> None:
    clock_values = iter(
        [
            datetime(2026, 12, 22, 15, 59, 59, tzinfo=UTC),
            datetime(2026, 12, 22, 16, 0, 1, tzinfo=UTC),
        ]
    )
    service = make_service(clock=lambda: next(clock_values))
    payload = provider_payload(
        start_utc=datetime(2026, 12, 22, 15, 0, tzinfo=UTC),
        current_epoch=int(datetime(2026, 12, 22, 15, 59, 59, tzinfo=UTC).timestamp()),
    )
    wire_weather(monkeypatch, service, payload)
    response = await service.get_weather("Tallahassee")
    assert response.hourly_forecast[0].time == "2026-12-22T11:00:00-05:00"


async def test_service_rejects_hours_outside_bounds_before_network(monkeypatch) -> None:
    service = make_service()
    session = wire_weather(monkeypatch, service)
    for hours in (0, 49, True):
        with pytest.raises(ValueError, match="Hours"):
            await service.get_weather("Tallahassee", hours=hours)  # type: ignore[arg-type]
    assert session.calls == []


async def test_missing_unit_metadata_key_is_malformed(monkeypatch) -> None:
    service = make_service()
    payload = provider_payload()
    del payload["hourly_units"]["snow_depth"]  # type: ignore[union-attr]
    wire_weather(monkeypatch, service, payload)
    with pytest.raises(MalformedProviderPayloadError):
        await service.get_weather("Tallahassee")


async def test_optional_unit_metadata_absent_with_null_values_is_valid(monkeypatch) -> None:
    service = make_service()
    payload = provider_payload()
    del payload["hourly_units"]["cloud_cover"]  # type: ignore[union-attr]
    del payload["hourly"]["cloud_cover"]  # type: ignore[union-attr]
    wire_weather(monkeypatch, service, payload)
    response = await service.get_weather("Tallahassee")
    assert all(item.cloud_cover.value is None for item in response.hourly_forecast)


async def test_get_daily_weather_defaults_fields_and_params(monkeypatch) -> None:
    service = make_service()
    session = wire_weather(monkeypatch, service, daily_provider_payload())

    response = await service.get_daily_weather("Tallahassee")

    assert response.location == "Tallahassee"
    assert response.country == "United States"
    assert response.timezone == "America/New_York"
    assert response.requested_days == 7
    assert response.unit_system == "metric"
    assert response.retrieved_at == "2026-12-22T15:30:00Z"
    assert response.forecast_source == "Open-Meteo model forecast"
    assert response.request_id
    assert "current_source" not in response.model_dump()
    assert len(response.daily_forecast) == 7
    assert [record.date for record in response.daily_forecast] == [
        "2026-12-22",
        "2026-12-23",
        "2026-12-24",
        "2026-12-25",
        "2026-12-26",
        "2026-12-27",
        "2026-12-28",
    ]
    first = response.daily_forecast[0]
    assert isinstance(first, DailyForecast)
    assert first.weather == "Partly cloudy"
    assert first.weather_code == 2
    assert first.temperature_max.value == 24.0
    assert first.temperature_max.unit == "°C"
    assert first.temperature_min.value == 14.0
    assert first.feels_like_max.value == 23.5
    assert first.feels_like_min.value == 13.0
    assert first.precipitation_probability_max.value == 20
    assert first.precipitation_probability_max.unit == "%"
    assert first.precipitation_total.value == 0.0
    assert first.precipitation_total.unit == "mm"
    assert first.wind_speed_max.value == 18.0
    assert first.wind_gusts_max.value == 30.0
    assert first.wind_direction.degrees == 245.0
    assert first.wind_direction.cardinal == "WSW"
    assert first.sunrise == "2026-12-22T07:30:00-05:00"
    assert first.sunset == "2026-12-22T17:45:00-05:00"
    assert first.uv_index_max.value == 4.5
    assert first.uv_index_max.unit == "UV index"
    params = session.calls[0]["params"]
    assert isinstance(params, dict)
    assert params["forecast_days"] == 7
    assert params["timeformat"] == "unixtime"
    assert params["timezone"] == "America/New_York"
    assert "daily" in params and "hourly" not in params and "current" not in params
    assert set(str(params["daily"]).split(",")) == {
        "weather_code",
        "temperature_2m_max",
        "temperature_2m_min",
        "apparent_temperature_max",
        "apparent_temperature_min",
        "precipitation_sum",
        "precipitation_probability_max",
        "wind_speed_10m_max",
        "wind_gusts_10m_max",
        "wind_direction_10m_dominant",
        "sunrise",
        "sunset",
        "uv_index_max",
    }
    assert params["temperature_unit"] == "celsius"
    assert params["wind_speed_unit"] == "kmh"
    assert params["precipitation_unit"] == "mm"


@pytest.mark.parametrize("days", [1, 16])
async def test_daily_honors_horizon_bounds(monkeypatch, days: int) -> None:
    service = make_service()
    session = wire_weather(monkeypatch, service, daily_provider_payload(count=days))

    response = await service.get_daily_weather("Tallahassee", days=days)

    assert response.requested_days == days
    assert len(response.daily_forecast) == days
    assert session.calls[0]["params"]["forecast_days"] == days


async def test_daily_trims_provider_days_to_requested_horizon(monkeypatch) -> None:
    service = make_service()
    wire_weather(monkeypatch, service, daily_provider_payload(count=8))

    response = await service.get_daily_weather("Tallahassee", days=3)

    assert len(response.daily_forecast) == 3
    assert response.requested_days == 3


async def test_daily_units_auto_us_imperial_and_legacy_fallback(monkeypatch) -> None:
    us_service = make_service()
    us_payload = daily_provider_payload(unit_system="imperial")
    session = wire_weather(
        monkeypatch, us_service, us_payload, location=location_data(country_code="US")
    )
    response = await us_service.get_daily_weather("Tallahassee", units="auto")
    assert response.unit_system == "imperial"
    record = response.daily_forecast[0]
    assert record.temperature_max.unit == "°F"
    assert record.feels_like_max.unit == "°F"
    assert record.precipitation_total.unit == "in"
    assert record.wind_speed_max.unit == "mph"
    assert record.wind_gusts_max.unit == "mph"
    params = session.calls[0]["params"]
    assert params["temperature_unit"] == "fahrenheit"
    assert params["wind_speed_unit"] == "mph"
    assert params["precipitation_unit"] == "inch"

    legacy_service = make_service()
    wire_weather(
        monkeypatch,
        legacy_service,
        daily_provider_payload(unit_system="imperial"),
        location=location_data(country="United States", country_code=None),
    )
    legacy = await legacy_service.get_daily_weather("Tallahassee", units="auto")
    assert legacy.unit_system == "imperial"
    assert legacy.daily_forecast[0].temperature_max.unit == "°F"

    fr_service = make_service()
    wire_weather(
        monkeypatch,
        fr_service,
        daily_provider_payload(unit_system="metric", timezone="Europe/Paris"),
        location=location_data(country="France", country_code="fr", timezone="Europe/Paris"),
    )
    fr_response = await fr_service.get_daily_weather("Paris", units="auto")
    assert fr_response.unit_system == "metric"
    assert fr_response.daily_forecast[0].temperature_max.unit == "°C"

    explicit_service = make_service()
    wire_weather(
        monkeypatch,
        explicit_service,
        daily_provider_payload(unit_system="imperial"),
        location=location_data(country="France", country_code="FR", timezone="Europe/Paris"),
    )
    explicit = await explicit_service.get_daily_weather("Paris", units="imperial")
    assert explicit.unit_system == "imperial"
    assert explicit.daily_forecast[0].temperature_max.unit == "°F"

    unknown_service = make_service()
    wire_weather(
        monkeypatch,
        unknown_service,
        daily_provider_payload(unit_system="metric", timezone="UTC"),
        location=location_data(country="", country_code=None, timezone="UTC"),
    )
    unknown = await unknown_service.get_daily_weather("Nowhere", units="auto")
    assert unknown.unit_system == "metric"
    assert unknown.daily_forecast[0].temperature_max.unit == "°C"


async def test_daily_missing_values_unknown_codes_and_null_direction(monkeypatch) -> None:
    service = make_service()
    payload = daily_provider_payload(
        count=3,
        daily_overrides={
            "weather_code": [999, None, 0],
            "wind_direction_10m_dominant": [None, 90, 180],
            "temperature_2m_max": [20.0],
            "temperature_2m_min": [],
            "sunrise": [None],
            "sunset": [],
            "uv_index_max": [1.0, 2.0],
        },
    )
    wire_weather(monkeypatch, service, payload)

    response = await service.get_daily_weather("Tallahassee")
    first, second, third = response.daily_forecast

    assert first.weather_code == 999
    assert first.weather == "Unknown (999)"
    assert first.temperature_max.value == 20.0
    assert first.temperature_min.value is None
    assert first.temperature_min.unit == "°C"
    assert first.wind_direction.degrees is None
    assert first.wind_direction.cardinal is None
    assert first.sunrise is None
    assert first.sunset is None
    assert first.uv_index_max.value == 1.0
    assert second.weather_code is None
    assert second.weather is None
    assert second.temperature_max.value is None
    assert second.sunrise is None
    assert second.uv_index_max.value == 2.0
    assert third.weather == "Clear sky"
    assert third.wind_direction.cardinal == "S"
    assert third.uv_index_max.value is None


async def test_daily_short_and_empty_time_returns_fewer_or_no_records(monkeypatch) -> None:
    service = make_service()
    wire_weather(monkeypatch, service, daily_provider_payload(count=2))
    response = await service.get_daily_weather("Tallahassee", days=7)
    assert response.requested_days == 7
    assert len(response.daily_forecast) == 2

    wire_weather(monkeypatch, service, daily_provider_payload(daily_overrides={"time": []}))
    empty_response = await service.get_daily_weather("Tallahassee")
    assert empty_response.daily_forecast == []
    assert empty_response.requested_days == 7

    tz = TZ_NY
    empty = service._build_daily_forecast({"time": []}, tz, -18000.0, 7, "metric")
    assert empty == []


async def test_daily_core_malformed_payloads_raise(monkeypatch) -> None:
    service = make_service()

    def base() -> dict[str, object]:
        return daily_provider_payload()

    payloads: list[dict[str, object]] = []
    missing = base()
    missing.pop("daily")
    payloads.append(missing)
    duplicate_date = base()
    daily_times = duplicate_date["daily"]["time"]  # type: ignore[index]
    duplicate_date["daily"]["time"] = [daily_times[0], daily_times[0] + 3600, *daily_times[2:]]  # type: ignore[index]
    payloads.append(duplicate_date)
    out_of_order = base()
    daily_times = out_of_order["daily"]["time"]  # type: ignore[index]
    out_of_order["daily"]["time"] = [daily_times[1], daily_times[0], *daily_times[2:]]  # type: ignore[index]
    payloads.append(out_of_order)
    overflow_date = base()
    overflow_date["daily"]["time"] = [253402300799]  # type: ignore[index]
    overflow_date["utc_offset_seconds"] = 3600
    payloads.append(overflow_date)
    for mutate in [
        lambda p: p.__setitem__("daily", []),
        lambda p: p["daily"].__setitem__("time", "not-a-list"),
        lambda p: p["daily"].pop("time"),
        lambda p: p["daily"].__setitem__("time", ["bad-epoch"]),
        lambda p: p["daily"].__setitem__("time", [True]),
        lambda p: p["daily"].__setitem__("time", [10**30]),
        lambda p: p["daily"].__setitem__("time", [float("inf")]),
        lambda p: p["daily"].__setitem__("sunrise", [10**30]),
        lambda p: p["daily"].__setitem__("sunset", [10**30]),
        lambda p: p["daily"].__setitem__("temperature_2m_max", "not-a-list"),
        lambda p: p.pop("utc_offset_seconds"),
        lambda p: p.__setitem__("utc_offset_seconds", True),
        lambda p: p.__setitem__("utc_offset_seconds", "bad"),
        lambda p: p.__setitem__("utc_offset_seconds", 1e30),
        lambda p: p.__setitem__("utc_offset_seconds", float("nan")),
        lambda p: p.pop("timezone"),
        lambda p: p.__setitem__("timezone", "Not/A_Zone"),
    ]:
        payload = base()
        mutate(payload)
        payloads.append(payload)

    for payload in payloads:
        wire_weather(monkeypatch, service, payload)
        with pytest.raises(MalformedProviderPayloadError):
            await service.get_daily_weather("Tallahassee")


@pytest.mark.parametrize(
    "key",
    [
        "temperature_2m_max",
        "temperature_2m_min",
        "apparent_temperature_max",
        "apparent_temperature_min",
        "precipitation_sum",
        "wind_speed_10m_max",
        "wind_gusts_10m_max",
        "precipitation_probability_max",
        "wind_direction_10m_dominant",
        "uv_index_max",
    ],
)
async def test_daily_unit_mismatch_raises(monkeypatch, key: str) -> None:
    service = make_service()
    payload = daily_provider_payload()
    payload["daily_units"][key] = "bad-unit"  # type: ignore[index]
    wire_weather(monkeypatch, service, payload)
    with pytest.raises(MalformedProviderPayloadError):
        await service.get_daily_weather("Tallahassee")


async def test_daily_missing_required_unit_metadata_raises(monkeypatch) -> None:
    service = make_service()
    missing = daily_provider_payload()
    del missing["daily_units"]["wind_gusts_10m_max"]  # type: ignore[union-attr]
    wire_weather(monkeypatch, service, missing)
    with pytest.raises(MalformedProviderPayloadError):
        await service.get_daily_weather("Tallahassee")


async def test_daily_legacy_timezone_auto_uses_response_timezone(monkeypatch) -> None:
    service = make_service()
    session = wire_weather(
        monkeypatch,
        service,
        daily_provider_payload(timezone="America/New_York"),
        location=location_data(timezone="auto"),
    )
    response = await service.get_daily_weather("Tallahassee")
    assert session.calls[0]["params"]["timezone"] == "auto"
    assert response.timezone == "America/New_York"
    assert response.daily_forecast[0].date == "2026-12-22"


async def test_daily_fixed_offset_date_labels_across_dst_with_iana_sunrise(monkeypatch) -> None:
    service = make_service()
    payload = daily_provider_payload(
        count=3,
        start_date=date(2026, 11, 1),
        utc_offset_seconds=-14400,
        sunrise_utc=datetime(2026, 11, 1, 11, 30, tzinfo=UTC),
        sunset_utc=datetime(2026, 11, 1, 21, 45, tzinfo=UTC),
    )
    wire_weather(monkeypatch, service, payload)

    response = await service.get_daily_weather("Tallahassee")

    assert [record.date for record in response.daily_forecast] == [
        "2026-11-01",
        "2026-11-02",
        "2026-11-03",
    ]
    # Nov 2 04:00 UTC is still Nov 1 in IANA New York; the label stays provider-intended.
    assert response.daily_forecast[1].date == "2026-11-02"
    assert response.daily_forecast[1].sunrise == "2026-11-02T06:30:00-05:00"
    assert response.daily_forecast[1].sunset == "2026-11-02T16:45:00-05:00"


async def test_daily_fractional_offset_date_labels_and_sunrise(monkeypatch) -> None:
    service = make_service()
    payload = daily_provider_payload(
        timezone="Asia/Kolkata",
        utc_offset_seconds=19800,
        start_date=date(2026, 12, 22),
        sunrise_utc=datetime(2026, 12, 22, 1, 0, tzinfo=UTC),
        sunset_utc=datetime(2026, 12, 22, 13, 0, tzinfo=UTC),
    )
    wire_weather(
        monkeypatch,
        service,
        payload,
        location=location_data(country_code="IN", country="India", timezone="Asia/Kolkata"),
    )

    response = await service.get_daily_weather("Kolkata")

    assert response.daily_forecast[0].date == "2026-12-22"
    assert response.daily_forecast[0].sunrise == "2026-12-22T06:30:00+05:30"
    assert response.daily_forecast[0].sunset == "2026-12-22T18:30:00+05:30"


async def test_daily_service_validates_location_and_days_before_network(monkeypatch) -> None:
    service = make_service()
    geocode_calls: list[str] = []
    session = wire_weather(
        monkeypatch, service, daily_provider_payload(), geocode_calls=geocode_calls
    )
    with pytest.raises(ValueError, match="empty"):
        await service.get_daily_weather("   ")
    for days in (0, 17, True):
        with pytest.raises(ValueError, match="Days"):
            await service.get_daily_weather("Tallahassee", days=days)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="Invalid units"):
        await service.get_daily_weather("Tallahassee", units="kelvin")  # type: ignore[arg-type]
    assert session.calls == []
    assert geocode_calls == []


@pytest.mark.parametrize("method_name", ["get_weather", "get_daily_weather"])
async def test_service_validates_units_before_network(monkeypatch, method_name: str) -> None:
    service = make_service()
    geocode_calls: list[str] = []
    session = wire_weather(
        monkeypatch,
        service,
        daily_provider_payload() if method_name == "get_daily_weather" else provider_payload(),
        geocode_calls=geocode_calls,
    )
    with pytest.raises(ValueError, match="Invalid units"):
        await getattr(service, method_name)("Tallahassee", units="kelvin")  # type: ignore[arg-type]
    assert session.calls == []
    assert geocode_calls == []


@pytest.mark.parametrize(
    ("method_name", "low", "high"),
    [("_validate_hours", 1, 48), ("_validate_days", 1, 16)],
)
def test_bounded_horizon_validators(method_name: str, low: int, high: int) -> None:
    validator = getattr(make_service(), method_name)
    assert validator(low) == low
    assert validator(high) == high
    for bad in (True, "7", 7.0, low - 1, high + 1):
        with pytest.raises(ValueError):
            validator(bad)


async def test_daily_request_id_and_correlated_logs(monkeypatch, caplog) -> None:
    caplog.set_level(logging.INFO, logger="mcp_weather")
    service = make_service()
    wire_weather(monkeypatch, service, daily_provider_payload())

    with request_context("outer-daily-id"):
        caplog.clear()
        response = await service.get_daily_weather("Tallahassee")
    records = [r for r in caplog.records if r.name == "mcp_weather.weather_service"]
    assert response.request_id == "outer-daily-id"
    assert records
    assert all(getattr(r, "request_id", None) == "outer-daily-id" for r in records)
    assert isinstance(response, DailyWeatherResponse)


@pytest.mark.parametrize("kwargs", [{}, {"hours": 3, "days": 3}])
async def test_fetch_weather_requires_exactly_one_horizon(kwargs) -> None:
    service = make_service()
    session = FakeSession(payload=daily_provider_payload())
    with pytest.raises(ValueError, match="exactly one"):
        await service._fetch_weather(session, 30.0, -84.0, **kwargs)  # type: ignore[arg-type]
    assert session.calls == []


async def test_daily_tool_end_to_end_uses_real_service(monkeypatch) -> None:
    from fastmcp import Client
    from jsonschema import validate

    from mcp_weather.config import AppConfig, WeatherServerConfig
    from mcp_weather.server import WeatherMCPServer, WeatherMCPService

    for discovery in ("eager", "dynamic"):
        config = AppConfig(
            server=WeatherServerConfig(
                transport="stdio", auth_enabled=False, tool_discovery=discovery
            )
        )
        app_service = WeatherMCPService(config)
        app_service.initialize()
        assert app_service.weather_service is not None
        assert app_service.geocoding_service is not None

        async def fake_get_location(current_session, location_name, *, use_cache: bool = True):
            return location_data()

        monkeypatch.setattr(
            app_service.weather_service.geocoding_service,
            "get_location_coordinates",
            fake_get_location,
        )
        session = FakeSession(payload=daily_provider_payload())
        monkeypatch.setattr(weather_service_module, "ClientSession", lambda s=session: s)
        app = WeatherMCPServer(config.server, app_service).create_mcp_app()
        async with Client(app) as client:
            if discovery == "eager":
                tools = {tool.name: tool for tool in await client.list_tools()}
                result = await client.call_tool(
                    "get_daily_weather", {"location": "Tallahassee"}, raise_on_error=False
                )
            else:
                result = await client.call_tool(
                    "call_tool",
                    {"name": "get_daily_weather", "arguments": {"location": "Tallahassee"}},
                    raise_on_error=False,
                )
            assert result.is_error is False
            assert result.structured_content is not None
            if discovery == "eager":
                schema = tools["get_daily_weather"].output_schema
                assert schema is not None
                validate(result.structured_content, schema)
            assert result.structured_content["requested_days"] == 7
            assert len(result.structured_content["daily_forecast"]) == 7
            assert result.structured_content["request_id"]
