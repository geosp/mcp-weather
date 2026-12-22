import pytest
from key_value.aio.stores.null import NullStore

from mcp_weather.config import WeatherAPIConfig
from mcp_weather.models import CurrentConditions, HourlyForecast
from mcp_weather.weather_service import WeatherService


def make_service() -> WeatherService:
    return WeatherService(WeatherAPIConfig(), NullStore())


def test_validate_location_strips_and_accepts_text() -> None:
    assert make_service()._validate_location("  Tallahassee, FL  ") == "Tallahassee, FL"


def test_validate_location_rejects_empty_text() -> None:
    with pytest.raises(ValueError, match="empty"):
        make_service()._validate_location("   ")


def test_validate_location_rejects_long_text() -> None:
    with pytest.raises(ValueError, match="too long"):
        make_service()._validate_location("x" * 101)


def test_format_weather_code_translates_known_code() -> None:
    assert make_service()._format_weather_code(2) == "Partly cloudy"
    assert make_service()._format_weather_code(999) == "Unknown (999)"


def test_format_wind_direction_translates_degrees() -> None:
    service = make_service()
    assert service._format_wind_direction(0) == "N"
    assert service._format_wind_direction(245) == "WSW"
    assert service._format_wind_direction(-1) == "Unknown"


def test_build_current_conditions_reads_api_fields() -> None:
    conditions = make_service()._build_current_conditions(
        {
            "temperature_2m": 22.5,
            "apparent_temperature": 21.8,
            "relative_humidity_2m": 65,
            "precipitation": 0.0,
            "weather_code": 2,
            "wind_speed_10m": 15.3,
            "wind_direction_10m": 245.0,
            "time": "2024-01-15T14:30:00",
        }
    )

    assert isinstance(conditions, CurrentConditions)
    assert conditions.temperature.value == 22.5
    assert conditions.temperature.unit == "°C"
    assert conditions.humidity.value == 65
    assert conditions.wind.speed == 15.3
    assert conditions.wind.direction == "WSW"
    assert conditions.weather == "Partly cloudy"
    assert conditions.time == "2024-01-15T14:30:00"


def test_build_hourly_forecast_reads_api_arrays() -> None:
    forecast = make_service()._build_hourly_forecast(
        {
            "time": ["2024-01-15T15:00:00", "2024-01-15T16:00:00"],
            "temperature_2m": [23.0, 24.0],
            "precipitation_probability": [20, 10],
            "precipitation": [0.1, 0.0],
            "weather_code": [2, 0],
            "wind_speed_10m": [12.5, 10.0],
        }
    )

    assert len(forecast) == 2
    assert isinstance(forecast[0], HourlyForecast)
    assert forecast[0].temperature.value == 23.0
    assert forecast[0].precipitation_probability.value == 20
    assert forecast[0].weather == "Partly cloudy"
    assert forecast[1].weather == "Clear sky"


def test_build_hourly_forecast_returns_empty_without_times() -> None:
    assert make_service()._build_hourly_forecast({}) == []
