"""
Weather service for interacting with Open-Meteo API

Handles weather data fetching, normalization, and typed response construction.
"""

from __future__ import annotations

import logging
import math
from collections.abc import Callable
from datetime import datetime
from typing import Any, cast
from zoneinfo import ZoneInfo

from aiohttp import ClientError, ClientSession, ClientTimeout
from fastmcp.exceptions import ToolError
from key_value.aio.protocols import AsyncKeyValue

from mcp_weather.config import WeatherAPIConfig
from mcp_weather.features.daily_weather.models import DailyForecast, DailyWeatherResponse
from mcp_weather.features.hourly_weather.models import (
    CurrentConditions,
    HourlyForecast,
    WeatherResponse,
)
from mcp_weather.geocoding_service import GeocodingService
from mcp_weather.shared.correlation import correlation_log, request_context
from mcp_weather.shared.http_utils import (
    MalformedProviderPayloadError,
    read_provider_json,
)
from mcp_weather.shared.models import (
    Coordinates,
    Measurement,
    UnitChoice,
    UnitSystem,
    WindData,
    WindDirection,
)
from mcp_weather.shared.time_utils import (
    current_age_seconds,
    ensure_utc,
    epoch_to_utc,
    format_epoch_local,
    format_fixed_offset_date,
    format_utc,
    next_local_hour_boundary,
    parse_zoneinfo,
    utc_now,
)
from mcp_weather.shared.units import (
    request_unit_params,
    resolve_unit_system,
    unit_profile,
    validate_provider_units,
)

logger = logging.getLogger(__name__)

CURRENT_VARIABLES = (
    "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,"
    "weather_code,wind_speed_10m,wind_direction_10m,wind_gusts_10m,cloud_cover,"
    "uv_index,is_day,rain,showers,snowfall"
)
HOURLY_VARIABLES = (
    "temperature_2m,apparent_temperature,relative_humidity_2m,"
    "precipitation_probability,precipitation,rain,showers,snowfall,snow_depth,"
    "weather_code,wind_speed_10m,wind_gusts_10m,wind_direction_10m,cloud_cover,"
    "uv_index,is_day"
)
DAILY_VARIABLES = (
    "weather_code,temperature_2m_max,temperature_2m_min,"
    "apparent_temperature_max,apparent_temperature_min,precipitation_sum,"
    "precipitation_probability_max,wind_speed_10m_max,wind_gusts_10m_max,"
    "wind_direction_10m_dominant,sunrise,sunset,uv_index_max"
)


class WeatherService:
    """Handles Open-Meteo weather retrieval and response construction."""

    WEATHER_CODES = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Foggy",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        56: "Light freezing drizzle",
        57: "Dense freezing drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        66: "Light freezing rain",
        67: "Heavy freezing rain",
        71: "Slight snow",
        73: "Moderate snow",
        75: "Heavy snow",
        77: "Snow grains",
        80: "Slight rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        85: "Slight snow showers",
        86: "Heavy snow showers",
        95: "Thunderstorm",
        96: "Thunderstorm with slight hail",
        97: "Heavy thunderstorm",
        99: "Thunderstorm with heavy hail",
    }

    WIND_DIRECTIONS = [
        "N",
        "NNE",
        "NE",
        "ENE",
        "E",
        "ESE",
        "SE",
        "SSE",
        "S",
        "SSW",
        "SW",
        "WSW",
        "W",
        "WNW",
        "NW",
        "NNW",
    ]

    def __init__(
        self,
        api_config: WeatherAPIConfig,
        cache: AsyncKeyValue,
        clock: Callable[[], datetime] | None = None,
    ):
        self.weather_url = api_config.weather_url
        self.cache = cache
        self.geocoding_service = GeocodingService(api_config.geocoding_url, cache)
        self.timeout = ClientTimeout(total=30, connect=10)
        self._clock = clock or utc_now
        correlation_log(
            logger, logging.INFO, f"Initialized WeatherService with weather={self.weather_url}"
        )

    def _validate_location(self, location: str) -> str:
        if not location or not location.strip():
            raise ValueError("Location cannot be empty")

        location = location.strip()
        if len(location) > 100:
            raise ValueError("Location name too long (max 100 characters)")
        return location

    @staticmethod
    def _validate_bounded_int(value: object, field: str, minimum: int, maximum: int) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
            raise ValueError(f"{field} must be an integer between {minimum} and {maximum}")
        return value

    def _validate_hours(self, hours: object) -> int:
        return self._validate_bounded_int(hours, "Hours", 1, 48)

    def _validate_days(self, days: object) -> int:
        return self._validate_bounded_int(days, "Days", 1, 16)

    def _validate_units(self, units: object) -> UnitChoice:
        if units not in ("metric", "imperial", "auto"):
            raise ValueError("Invalid units")
        return units

    def _format_weather_code(self, code: int | None) -> str | None:
        if code is None:
            return None
        return self.WEATHER_CODES.get(code, f"Unknown ({code})")

    def _format_wind_direction(self, degrees: float | None) -> str | None:
        if degrees is None:
            return None
        if degrees < 0 or degrees > 360:
            return "Unknown"
        idx = int((degrees + 11.25) / 22.5) % 16
        return self.WIND_DIRECTIONS[idx]

    def _number_or_none(self, value: object, field: str) -> float | None:
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise MalformedProviderPayloadError(f"invalid numeric field {field}")
        number = float(value)
        if not math.isfinite(number):
            raise MalformedProviderPayloadError(f"non-finite numeric field {field}")
        return number

    def _weather_code_or_none(self, value: object) -> int | None:
        if value is None:
            return None
        if isinstance(value, bool):
            raise MalformedProviderPayloadError("invalid weather_code")
        if isinstance(value, int):
            return value
        if isinstance(value, float) and value.is_integer():
            return int(value)
        raise MalformedProviderPayloadError("invalid weather_code")

    def _is_day_or_none(self, value: object) -> bool | None:
        if value is None:
            return None
        if isinstance(value, bool):
            return value
        if isinstance(value, int) and value in (0, 1):
            return bool(value)
        raise MalformedProviderPayloadError("invalid is_day")

    def _measurement(
        self,
        data: dict[str, Any],
        key: str,
        unit: str,
    ) -> Measurement:
        return Measurement(value=self._number_or_none(data.get(key), key), unit=unit)

    def _value_array(self, data: dict[str, Any], key: str) -> list[Any]:
        if key not in data or data[key] is None:
            return []
        value = data[key]
        if not isinstance(value, list):
            raise MalformedProviderPayloadError(f"{key} must be a list")
        return value

    def _array_number(self, values: list[Any], index: int, field: str) -> float | None:
        if index >= len(values):
            return None
        return self._number_or_none(values[index], field)

    def _array_weather_code(self, values: list[Any], index: int) -> int | None:
        if index >= len(values):
            return None
        return self._weather_code_or_none(values[index])

    def _array_is_day(self, values: list[Any], index: int) -> bool | None:
        if index >= len(values):
            return None
        return self._is_day_or_none(values[index])

    def _epoch_local(self, value: object, field: str, tz: ZoneInfo) -> tuple[str, datetime]:
        try:
            epoch = epoch_to_utc(value, field)
        except ValueError as exc:
            raise MalformedProviderPayloadError(str(exc)) from None
        return format_epoch_local(epoch.timestamp(), tz), epoch

    def _parse_current_time(
        self, current_data: dict[str, Any], tz: ZoneInfo
    ) -> tuple[str | None, datetime | None]:
        value = current_data.get("time")
        if value is None:
            return None, None
        return self._epoch_local(value, "current.time", tz)

    def _build_current_conditions(
        self,
        current_data: dict[str, Any],
        tz: ZoneInfo,
        unit_system: UnitSystem = "metric",
        parsed_time: tuple[str | None, datetime | None] | None = None,
    ) -> CurrentConditions:
        if not isinstance(current_data, dict):
            raise MalformedProviderPayloadError("current must be an object")

        profile = unit_profile(unit_system)
        weather_code = self._weather_code_or_none(current_data.get("weather_code"))
        degrees = self._number_or_none(current_data.get("wind_direction_10m"), "wind_direction_10m")
        time_value, _ = (
            parsed_time if parsed_time is not None else self._parse_current_time(current_data, tz)
        )

        return CurrentConditions(
            temperature=self._measurement(current_data, "temperature_2m", profile.temperature),
            feels_like=self._measurement(current_data, "apparent_temperature", profile.temperature),
            humidity=self._measurement(current_data, "relative_humidity_2m", "%"),
            precipitation=self._measurement(current_data, "precipitation", profile.precipitation),
            wind=WindData(
                speed=self._number_or_none(current_data.get("wind_speed_10m"), "wind_speed_10m"),
                gust_speed=self._number_or_none(
                    current_data.get("wind_gusts_10m"), "wind_gusts_10m"
                ),
                direction_degrees=degrees,
                direction=self._format_wind_direction(degrees),
                unit=profile.wind_speed,
            ),
            weather=self._format_weather_code(weather_code),
            weather_code=weather_code,
            time=time_value,
            is_day=self._is_day_or_none(current_data.get("is_day")),
            cloud_cover=self._measurement(current_data, "cloud_cover", "%"),
            uv_index=self._measurement(current_data, "uv_index", "UV index"),
            rain=self._measurement(current_data, "rain", profile.precipitation),
            showers=self._measurement(current_data, "showers", profile.precipitation),
            snowfall=self._measurement(current_data, "snowfall", profile.snowfall),
        )

    async def _fetch_weather(
        self,
        session: ClientSession,
        latitude: float,
        longitude: float,
        *,
        timezone: str = "auto",
        unit_system: UnitSystem = "metric",
        hours: int | None = None,
        days: int | None = None,
    ) -> dict[str, Any]:
        if (hours is None) == (days is None):
            raise ValueError("Provide exactly one of hours or days")
        params: dict[str, str | int | float] = {
            "latitude": latitude,
            "longitude": longitude,
            "timezone": timezone,
            "timeformat": "unixtime",
            **request_unit_params(unit_system),
        }
        if hours is not None:
            hours = self._validate_hours(hours)
            params.update(
                {
                    "current": CURRENT_VARIABLES,
                    "hourly": HOURLY_VARIABLES,
                    "forecast_hours": hours + 2,
                }
            )
        else:
            days = self._validate_days(days)
            params.update({"daily": DAILY_VARIABLES, "forecast_days": days})

        try:
            async with session.get(self.weather_url, params=params, timeout=self.timeout) as resp:
                if resp.status != 200:
                    correlation_log(
                        logger,
                        logging.ERROR,
                        "Weather API request failed",
                        status=resp.status,
                    )
                    raise ToolError("Weather service unavailable")

                data = await read_provider_json(resp)
                if hours is not None:
                    validate_provider_units(data, unit_system, ("current", "hourly"))
                else:
                    validate_provider_units(data, unit_system, ("daily",))
                correlation_log(
                    logger,
                    logging.DEBUG,
                    f"Fetched weather data for ({latitude}, {longitude})",
                )
                return data
        except ToolError:
            raise
        except MalformedProviderPayloadError:
            raise
        except (ClientError, TimeoutError) as exc:
            correlation_log(
                logger,
                logging.ERROR,
                "Weather API request failed",
                error_type=type(exc).__name__,
            )
            raise ToolError("Weather service unavailable") from None
        except Exception as exc:
            correlation_log(
                logger,
                logging.ERROR,
                "Weather API unexpected error",
                error_type=type(exc).__name__,
            )
            raise

    def _build_hourly_forecast(
        self,
        hourly_data: dict[str, Any],
        tz: ZoneInfo,
        boundary: datetime,
        hours: int,
        unit_system: UnitSystem = "metric",
    ) -> list[HourlyForecast]:
        if not isinstance(hourly_data, dict):
            raise MalformedProviderPayloadError("hourly must be an object")
        if "time" not in hourly_data or not isinstance(hourly_data["time"], list):
            raise MalformedProviderPayloadError("hourly.time must be a list")

        time_values = hourly_data["time"]
        epochs: list[datetime] = []
        for value in time_values:
            try:
                epochs.append(epoch_to_utc(value, "hourly.time"))
            except ValueError as exc:
                raise MalformedProviderPayloadError(str(exc)) from None
        for previous, current in zip(epochs[:-1], epochs[1:], strict=True):
            if current <= previous:
                raise MalformedProviderPayloadError("hourly timestamps must be strictly increasing")

        temps = self._value_array(hourly_data, "temperature_2m")
        feels = self._value_array(hourly_data, "apparent_temperature")
        humidities = self._value_array(hourly_data, "relative_humidity_2m")
        precip_prob = self._value_array(hourly_data, "precipitation_probability")
        precip = self._value_array(hourly_data, "precipitation")
        rain = self._value_array(hourly_data, "rain")
        showers = self._value_array(hourly_data, "showers")
        snowfall = self._value_array(hourly_data, "snowfall")
        snow_depth = self._value_array(hourly_data, "snow_depth")
        weather_codes = self._value_array(hourly_data, "weather_code")
        wind_speeds = self._value_array(hourly_data, "wind_speed_10m")
        wind_gusts = self._value_array(hourly_data, "wind_gusts_10m")
        wind_directions = self._value_array(hourly_data, "wind_direction_10m")
        cloud_cover = self._value_array(hourly_data, "cloud_cover")
        uv_index = self._value_array(hourly_data, "uv_index")
        is_day_values = self._value_array(hourly_data, "is_day")

        selected = [i for i, dt in enumerate(epochs) if dt >= boundary][:hours]
        profile = unit_profile(unit_system)
        forecast: list[HourlyForecast] = []
        for index in selected:
            degrees = self._array_number(wind_directions, index, "wind_direction_10m")
            code = self._array_weather_code(weather_codes, index)
            dt = epochs[index]
            forecast.append(
                HourlyForecast(
                    time=format_epoch_local(dt.timestamp(), tz),
                    temperature=Measurement(
                        value=self._array_number(temps, index, "temperature_2m"),
                        unit=profile.temperature,
                    ),
                    precipitation_probability=Measurement(
                        value=self._array_number(precip_prob, index, "precipitation_probability"),
                        unit="%",
                    ),
                    precipitation=Measurement(
                        value=self._array_number(precip, index, "precipitation"),
                        unit=profile.precipitation,
                    ),
                    weather=self._format_weather_code(code),
                    weather_code=code,
                    feels_like=Measurement(
                        value=self._array_number(feels, index, "apparent_temperature"),
                        unit=profile.temperature,
                    ),
                    humidity=Measurement(
                        value=self._array_number(humidities, index, "relative_humidity_2m"),
                        unit="%",
                    ),
                    wind_gusts=Measurement(
                        value=self._array_number(wind_gusts, index, "wind_gusts_10m"),
                        unit=profile.wind_speed,
                    ),
                    wind_direction=WindDirection(
                        degrees=degrees,
                        cardinal=self._format_wind_direction(degrees),
                    ),
                    cloud_cover=Measurement(
                        value=self._array_number(cloud_cover, index, "cloud_cover"),
                        unit="%",
                    ),
                    uv_index=Measurement(
                        value=self._array_number(uv_index, index, "uv_index"),
                        unit="UV index",
                    ),
                    rain=Measurement(
                        value=self._array_number(rain, index, "rain"),
                        unit=profile.precipitation,
                    ),
                    showers=Measurement(
                        value=self._array_number(showers, index, "showers"),
                        unit=profile.precipitation,
                    ),
                    snowfall=Measurement(
                        value=self._array_number(snowfall, index, "snowfall"),
                        unit=profile.snowfall,
                    ),
                    snow_depth=Measurement(
                        value=self._array_number(snow_depth, index, "snow_depth"),
                        unit=profile.snow_depth,
                    ),
                    wind_speed=Measurement(
                        value=self._array_number(wind_speeds, index, "wind_speed_10m"),
                        unit=profile.wind_speed,
                    ),
                    is_day=self._array_is_day(is_day_values, index),
                )
            )
        return forecast

    def _parse_utc_offset_seconds(self, data: dict[str, Any]) -> float:
        value = data.get("utc_offset_seconds")
        if value is None:
            raise MalformedProviderPayloadError("invalid utc_offset_seconds")
        offset = self._number_or_none(value, "utc_offset_seconds")
        assert offset is not None
        if not -86400 <= offset <= 86400:
            raise MalformedProviderPayloadError("invalid utc_offset_seconds")
        return offset

    def _array_local_time(
        self,
        values: list[Any],
        index: int,
        field: str,
        tz: ZoneInfo,
    ) -> str | None:
        if index >= len(values):
            return None
        value = values[index]
        if value is None:
            return None
        return self._epoch_local(value, field, tz)[0]

    def _build_daily_forecast(
        self,
        daily_data: dict[str, Any],
        tz: ZoneInfo,
        utc_offset_seconds: float,
        days: int,
        unit_system: UnitSystem = "metric",
    ) -> list[DailyForecast]:
        if not isinstance(daily_data, dict):
            raise MalformedProviderPayloadError("daily must be an object")
        if "time" not in daily_data or not isinstance(daily_data["time"], list):
            raise MalformedProviderPayloadError("daily.time must be a list")

        time_values = daily_data["time"]
        parsed_times: list[datetime] = []
        for value in time_values:
            try:
                parsed_times.append(epoch_to_utc(value, "daily.time"))
            except ValueError as exc:
                raise MalformedProviderPayloadError(str(exc)) from None
        try:
            provider_dates = [
                format_fixed_offset_date(value, utc_offset_seconds) for value in parsed_times
            ]
        except (OverflowError, ValueError):
            raise MalformedProviderPayloadError("invalid daily date") from None
        for previous, current in zip(provider_dates[:-1], provider_dates[1:], strict=True):
            if current <= previous:
                raise MalformedProviderPayloadError(
                    "daily dates must be unique and strictly increasing"
                )

        codes = self._value_array(daily_data, "weather_code")
        temps_max = self._value_array(daily_data, "temperature_2m_max")
        temps_min = self._value_array(daily_data, "temperature_2m_min")
        feels_max = self._value_array(daily_data, "apparent_temperature_max")
        feels_min = self._value_array(daily_data, "apparent_temperature_min")
        precip_prob_max = self._value_array(daily_data, "precipitation_probability_max")
        precip_sum = self._value_array(daily_data, "precipitation_sum")
        wind_speed_max = self._value_array(daily_data, "wind_speed_10m_max")
        wind_gusts_max = self._value_array(daily_data, "wind_gusts_10m_max")
        wind_directions = self._value_array(daily_data, "wind_direction_10m_dominant")
        sunrises = self._value_array(daily_data, "sunrise")
        sunsets = self._value_array(daily_data, "sunset")
        uv_index_max = self._value_array(daily_data, "uv_index_max")

        profile = unit_profile(unit_system)
        forecast: list[DailyForecast] = []
        for index in range(min(len(parsed_times), days)):
            degrees = self._array_number(wind_directions, index, "wind_direction_10m_dominant")
            code = self._array_weather_code(codes, index)
            forecast.append(
                DailyForecast(
                    date=provider_dates[index],
                    weather=self._format_weather_code(code),
                    weather_code=code,
                    temperature_max=Measurement(
                        value=self._array_number(temps_max, index, "temperature_2m_max"),
                        unit=profile.temperature,
                    ),
                    temperature_min=Measurement(
                        value=self._array_number(temps_min, index, "temperature_2m_min"),
                        unit=profile.temperature,
                    ),
                    feels_like_max=Measurement(
                        value=self._array_number(feels_max, index, "apparent_temperature_max"),
                        unit=profile.temperature,
                    ),
                    feels_like_min=Measurement(
                        value=self._array_number(feels_min, index, "apparent_temperature_min"),
                        unit=profile.temperature,
                    ),
                    precipitation_probability_max=Measurement(
                        value=self._array_number(
                            precip_prob_max, index, "precipitation_probability_max"
                        ),
                        unit="%",
                    ),
                    precipitation_total=Measurement(
                        value=self._array_number(precip_sum, index, "precipitation_sum"),
                        unit=profile.precipitation,
                    ),
                    wind_speed_max=Measurement(
                        value=self._array_number(wind_speed_max, index, "wind_speed_10m_max"),
                        unit=profile.wind_speed,
                    ),
                    wind_gusts_max=Measurement(
                        value=self._array_number(wind_gusts_max, index, "wind_gusts_10m_max"),
                        unit=profile.wind_speed,
                    ),
                    wind_direction=WindDirection(
                        degrees=degrees,
                        cardinal=self._format_wind_direction(degrees),
                    ),
                    sunrise=self._array_local_time(sunrises, index, "sunrise", tz),
                    sunset=self._array_local_time(sunsets, index, "sunset", tz),
                    uv_index_max=Measurement(
                        value=self._array_number(uv_index_max, index, "uv_index_max"),
                        unit="UV index",
                    ),
                )
            )
        return forecast

    async def get_daily_weather(
        self,
        location: str,
        days: int = 7,
        units: UnitChoice = "metric",
    ) -> DailyWeatherResponse:
        location = self._validate_location(location)
        days = self._validate_days(days)
        units = self._validate_units(units)
        with request_context() as request_id:
            correlation_log(logger, logging.INFO, f"Fetching daily weather for: {location}")

            async with ClientSession() as session:
                location_data = await self.geocoding_service.get_location_coordinates(
                    session, location
                )
                unit_system = resolve_unit_system(
                    units, location_data.country_code, location_data.country
                )
                tz_for_request = (
                    location_data.timezone
                    if parse_zoneinfo(location_data.timezone) is not None
                    else "auto"
                )
                weather_data = await self._fetch_weather(
                    session,
                    location_data.latitude,
                    location_data.longitude,
                    timezone=tz_for_request,
                    unit_system=unit_system,
                    days=days,
                )

            retrieved_at = ensure_utc(self._clock())
            daily_data = weather_data.get("daily")
            if not isinstance(daily_data, dict):
                raise MalformedProviderPayloadError("daily must be an object")

            timezone_name = weather_data.get("timezone")
            tz = parse_zoneinfo(timezone_name)
            if tz is None:
                raise MalformedProviderPayloadError("weather response has no valid timezone")

            utc_offset_seconds = self._parse_utc_offset_seconds(weather_data)
            daily_forecast = self._build_daily_forecast(
                daily_data, tz, utc_offset_seconds, days, unit_system
            )

            response = DailyWeatherResponse(
                location=location_data.name,
                country=location_data.country,
                coordinates=Coordinates(
                    latitude=location_data.latitude,
                    longitude=location_data.longitude,
                ),
                timezone=cast(str, timezone_name),
                requested_days=days,
                unit_system=unit_system,
                retrieved_at=format_utc(retrieved_at),
                request_id=request_id,
                daily_forecast=daily_forecast,
            )

            correlation_log(
                logger,
                logging.INFO,
                f"Successfully fetched daily weather for {location_data.name}",
            )
            return response

    async def get_weather(
        self,
        location: str,
        hours: int = 12,
        units: UnitChoice = "metric",
    ) -> WeatherResponse:
        location = self._validate_location(location)
        hours = self._validate_hours(hours)
        units = self._validate_units(units)
        with request_context() as request_id:
            correlation_log(logger, logging.INFO, f"Fetching weather for: {location}")
            request_time = ensure_utc(self._clock())

            async with ClientSession() as session:
                location_data = await self.geocoding_service.get_location_coordinates(
                    session, location
                )
                unit_system = resolve_unit_system(
                    units, location_data.country_code, location_data.country
                )
                tz_for_request = (
                    location_data.timezone
                    if parse_zoneinfo(location_data.timezone) is not None
                    else "auto"
                )
                weather_data = await self._fetch_weather(
                    session,
                    location_data.latitude,
                    location_data.longitude,
                    timezone=tz_for_request,
                    unit_system=unit_system,
                    hours=hours,
                )

            retrieved_at = ensure_utc(self._clock())
            current_data = weather_data.get("current")
            hourly_data = weather_data.get("hourly")
            if not isinstance(current_data, dict) or not isinstance(hourly_data, dict):
                raise MalformedProviderPayloadError("current and hourly must be objects")

            timezone_name = weather_data.get("timezone")
            tz = parse_zoneinfo(timezone_name)
            if tz is None:
                raise MalformedProviderPayloadError("weather response has no valid timezone")

            parsed_time = self._parse_current_time(current_data, tz)
            current_conditions = self._build_current_conditions(
                current_data, tz, unit_system, parsed_time
            )
            _, current_dt = parsed_time
            boundary = next_local_hour_boundary(request_time, tz)
            hourly_forecast = self._build_hourly_forecast(
                hourly_data, tz, boundary, hours, unit_system
            )

            response = WeatherResponse(
                location=location_data.name,
                country=location_data.country,
                coordinates=Coordinates(
                    latitude=location_data.latitude,
                    longitude=location_data.longitude,
                ),
                timezone=cast(str, timezone_name),
                current_conditions=current_conditions,
                hourly_forecast=hourly_forecast,
                unit_system=unit_system,
                requested_hours=hours,
                retrieved_at=format_utc(retrieved_at),
                current_age_seconds=current_age_seconds(retrieved_at, current_dt),
                request_id=request_id,
            )

            correlation_log(
                logger,
                logging.INFO,
                f"Successfully fetched weather for {location_data.name}",
            )
            return response
