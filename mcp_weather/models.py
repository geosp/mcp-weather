"""
Pydantic models for Weather MCP Server

Defines request and response schemas for API endpoints and MCP tools.
"""

from mcp_weather.features.hourly_weather.models import (
    CurrentConditions,
    ForecastRequest,
    HourlyForecast,
    WeatherRequest,
    WeatherResponse,
)
from mcp_weather.location_data import LocationData
from mcp_weather.shared.models import (
    Coordinates,
    LocationInfo,
    Measurement,
    WindData,
)

__all__ = [
    "Coordinates",
    "CurrentConditions",
    "ForecastRequest",
    "HourlyForecast",
    "LocationData",
    "LocationInfo",
    "Measurement",
    "WeatherRequest",
    "WeatherResponse",
    "WindData",
]
