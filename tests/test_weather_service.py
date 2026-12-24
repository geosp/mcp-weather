import json
import logging
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from key_value.aio.stores.null import NullStore

import mcp_weather.weather_service as weather_service_module
from mcp_weather.config import WeatherAPIConfig
from mcp_weather.location_data import LocationData
from mcp_weather.models import CurrentConditions, HourlyForecast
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
):
    session = FakeSession(payload=payload)

    async def fake_get_location(current_session, location_name, *, use_cache: bool = True):
        return location or location_data()

    monkeypatch.setattr(service.geocoding_service, "get_location_coordinates", fake_get_location)
    monkeypatch.setattr(weather_service_module, "ClientSession", lambda: session)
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
    assert resolve_unit_system("auto", country_code="FR", country="France") == "metric"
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
