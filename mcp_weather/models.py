"""
Pydantic models for Weather MCP Server

Defines request and response schemas for API endpoints and MCP tools.
"""

from mcp_weather.features.daily_weather.models import (
    DailyForecast,
    DailyWeatherRequest,
    DailyWeatherResponse,
)
from mcp_weather.features.hourly_weather.models import (
    CurrentConditions,
    ForecastRequest,
    HourlyForecast,
    HourlyWeatherRequest,
    WeatherRequest,
    WeatherResponse,
)
from mcp_weather.location_data import LocationData
from mcp_weather.shared.models import (
    Coordinates,
    LocationInfo,
    Measurement,
    UnitChoice,
    UnitSystem,
    WindData,
    WindDirection,
)

__all__ = [
    "Coordinates",
    "CurrentConditions",
    "DailyForecast",
    "DailyWeatherRequest",
    "DailyWeatherResponse",
    "ForecastRequest",
    "HourlyForecast",
    "HourlyWeatherRequest",
    "LocationData",
    "LocationInfo",
    "Measurement",
    "UnitChoice",
    "UnitSystem",
    "WeatherRequest",
    "WeatherResponse",
    "WindData",
    "WindDirection",
]
