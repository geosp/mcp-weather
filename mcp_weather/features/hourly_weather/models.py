"""
Models for the Hourly Weather feature

Defines request and response models for the hourly weather forecast feature.
"""

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from mcp_weather.shared.models import (
    Coordinates,
    LocationRequest,
    Measurement,
    UnitChoice,
    UnitSystem,
    WindData,
    WindDirection,
)

# ============================================================================
# Request Models
# ============================================================================


class WeatherRequest(LocationRequest):
    """Request model for weather data"""


class HourlyWeatherRequest(WeatherRequest):
    """Request model for rolling hourly weather data."""

    hours: StrictInt = Field(default=12, ge=1, le=48, description="Number of upcoming hours (1-48)")
    units: UnitChoice = Field(
        default="metric", description="Unit system: metric, imperial, or auto"
    )


class ForecastRequest(WeatherRequest):
    """Deprecated legacy request model for extended forecasts.

    Use HourlyWeatherRequest or DailyWeatherRequest for new code.
    """

    days: int = Field(default=1, ge=1, le=7, description="Number of forecast days (1-7)")

    model_config = ConfigDict(json_schema_extra={"example": {"location": "Tallahassee", "days": 3}})


# ============================================================================
# Response Models - Components
# ============================================================================


class CurrentConditions(BaseModel):
    """Current weather conditions"""

    temperature: Measurement = Field(..., description="Current temperature")
    feels_like: Measurement = Field(..., description="Apparent temperature")
    humidity: Measurement = Field(..., description="Relative humidity")
    precipitation: Measurement = Field(..., description="Current precipitation")
    wind: WindData = Field(..., description="Wind information")
    weather: str | None = Field(..., description="Weather description")
    weather_code: int | None = Field(..., description="WMO weather code")
    time: str | None = Field(..., description="Model valid time (offset-aware ISO format)")
    is_day: bool | None = Field(..., description="Whether it is daytime")
    cloud_cover: Measurement = Field(..., description="Cloud cover")
    uv_index: Measurement = Field(..., description="UV index")
    rain: Measurement = Field(..., description="Rain amount")
    showers: Measurement = Field(..., description="Shower amount")
    snowfall: Measurement = Field(..., description="Snowfall amount")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "temperature": {"value": 22.5, "unit": "°C"},
                "feels_like": {"value": 21.8, "unit": "°C"},
                "humidity": {"value": 65, "unit": "%"},
                "precipitation": {"value": 0.0, "unit": "mm"},
                "wind": {
                    "speed": 15.3,
                    "gust_speed": 25.0,
                    "direction_degrees": 245.0,
                    "direction": "WSW",
                    "unit": "km/h",
                },
                "weather": "Partly cloudy",
                "weather_code": 2,
                "time": "2024-01-15T14:30:00-05:00",
                "is_day": True,
                "cloud_cover": {"value": 40, "unit": "%"},
                "uv_index": {"value": 3.2, "unit": "UV index"},
                "rain": {"value": 0.0, "unit": "mm"},
                "showers": {"value": 0.0, "unit": "mm"},
                "snowfall": {"value": 0.0, "unit": "cm"},
            }
        }
    )


class HourlyForecast(BaseModel):
    """Hourly forecast data point"""

    time: str = Field(..., description="Forecast time (offset-aware ISO format)")
    temperature: Measurement = Field(..., description="Temperature forecast")
    precipitation_probability: Measurement = Field(..., description="Chance of precipitation")
    precipitation: Measurement = Field(..., description="Expected precipitation amount")
    weather: str | None = Field(..., description="Weather description")
    weather_code: int | None = Field(..., description="WMO weather code")
    feels_like: Measurement = Field(..., description="Apparent temperature")
    humidity: Measurement = Field(..., description="Relative humidity")
    wind_gusts: Measurement = Field(..., description="Wind gusts")
    wind_direction: WindDirection = Field(..., description="Wind direction")
    cloud_cover: Measurement = Field(..., description="Cloud cover")
    uv_index: Measurement = Field(..., description="UV index")
    rain: Measurement = Field(..., description="Rain amount")
    showers: Measurement = Field(..., description="Shower amount")
    snowfall: Measurement = Field(..., description="Snowfall amount")
    snow_depth: Measurement = Field(..., description="Snow depth")
    wind_speed: Measurement = Field(..., description="Wind speed forecast")
    is_day: bool | None = Field(..., description="Whether it is daytime")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "time": "2024-01-15T15:00:00-05:00",
                "temperature": {"value": 23.0, "unit": "°C"},
                "precipitation_probability": {"value": 20, "unit": "%"},
                "precipitation": {"value": 0.1, "unit": "mm"},
                "weather": "Partly cloudy",
                "weather_code": 2,
                "feels_like": {"value": 22.0, "unit": "°C"},
                "humidity": {"value": 60, "unit": "%"},
                "wind_gusts": {"value": 20.0, "unit": "km/h"},
                "wind_direction": {"degrees": 245.0, "cardinal": "WSW"},
                "cloud_cover": {"value": 30, "unit": "%"},
                "uv_index": {"value": 1.0, "unit": "UV index"},
                "rain": {"value": 0.05, "unit": "mm"},
                "showers": {"value": 0.02, "unit": "mm"},
                "snowfall": {"value": 0.0, "unit": "cm"},
                "snow_depth": {"value": 0.0, "unit": "m"},
                "wind_speed": {"value": 12.5, "unit": "km/h"},
                "is_day": True,
            }
        }
    )


# ============================================================================
# Main Response Model
# ============================================================================


class WeatherResponse(BaseModel):
    """Complete weather response"""

    location: str = Field(..., description="Location name")
    country: str = Field(default="", description="Country name")
    coordinates: Coordinates = Field(..., description="Geographic coordinates")
    timezone: str = Field(default="UTC", description="Local timezone")
    current_conditions: CurrentConditions = Field(..., description="Current weather")
    hourly_forecast: list[HourlyForecast] = Field(
        ..., description="Upcoming hourly forecast for the requested horizon"
    )
    data_source: str = Field(
        default="Open-Meteo API (https://open-meteo.com)",
        description="Weather data source attribution",
    )
    unit_system: UnitSystem = Field(..., description="Effective unit system used")
    requested_hours: int = Field(..., ge=1, le=48, description="Requested hourly horizon")
    retrieved_at: str = Field(..., description="UTC retrieval timestamp (RFC 3339 Z)")
    current_age_seconds: int | None = Field(
        default=None,
        description="Age of current conditions in whole seconds; null if unknown/future",
    )
    current_source: str = Field(
        default="Open-Meteo model estimate (not a station observation)",
        description="Current conditions source provenance",
    )
    forecast_source: str = Field(
        default="Open-Meteo model forecast",
        description="Forecast source provenance",
    )
    request_id: str = Field(..., description="Per-call correlation identifier")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "location": "Tallahassee",
                "country": "United States",
                "coordinates": {"latitude": 30.4383, "longitude": -84.2807},
                "timezone": "America/New_York",
                "current_conditions": {
                    "temperature": {"value": 22.5, "unit": "°C"},
                    "feels_like": {"value": 21.8, "unit": "°C"},
                    "humidity": {"value": 65, "unit": "%"},
                    "precipitation": {"value": 0.0, "unit": "mm"},
                    "wind": {
                        "speed": 15.3,
                        "gust_speed": 25.0,
                        "direction_degrees": 245.0,
                        "direction": "WSW",
                        "unit": "km/h",
                    },
                    "weather": "Partly cloudy",
                    "weather_code": 2,
                    "time": "2024-01-15T14:30:00-05:00",
                    "is_day": True,
                    "cloud_cover": {"value": 40, "unit": "%"},
                    "uv_index": {"value": 3.2, "unit": "UV index"},
                    "rain": {"value": 0.0, "unit": "mm"},
                    "showers": {"value": 0.0, "unit": "mm"},
                    "snowfall": {"value": 0.0, "unit": "cm"},
                },
                "hourly_forecast": [
                    {
                        "time": "2024-01-15T15:00:00-05:00",
                        "temperature": {"value": 23.0, "unit": "°C"},
                        "precipitation_probability": {"value": 20, "unit": "%"},
                        "precipitation": {"value": 0.1, "unit": "mm"},
                        "weather": "Partly cloudy",
                        "weather_code": 2,
                        "feels_like": {"value": 22.0, "unit": "°C"},
                        "humidity": {"value": 60, "unit": "%"},
                        "wind_gusts": {"value": 20.0, "unit": "km/h"},
                        "wind_direction": {"degrees": 245.0, "cardinal": "WSW"},
                        "cloud_cover": {"value": 30, "unit": "%"},
                        "uv_index": {"value": 1.0, "unit": "UV index"},
                        "rain": {"value": 0.05, "unit": "mm"},
                        "showers": {"value": 0.02, "unit": "mm"},
                        "snowfall": {"value": 0.0, "unit": "cm"},
                        "snow_depth": {"value": 0.0, "unit": "m"},
                        "wind_speed": {"value": 12.5, "unit": "km/h"},
                        "is_day": True,
                    }
                ],
                "data_source": "Open-Meteo API (https://open-meteo.com)",
                "unit_system": "metric",
                "requested_hours": 12,
                "retrieved_at": "2024-01-15T19:30:00Z",
                "current_age_seconds": 0,
                "current_source": "Open-Meteo model estimate (not a station observation)",
                "forecast_source": "Open-Meteo model forecast",
                "request_id": "example-request-id",
            }
        }
    )
