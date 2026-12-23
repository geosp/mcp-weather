"""
Models for the Daily Weather feature

Defines request and response models for the daily weather forecast feature.
"""

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from mcp_weather.shared.models import (
    Coordinates,
    LocationRequest,
    Measurement,
    UnitChoice,
    UnitSystem,
    WindDirection,
)

# ============================================================================
# Request Models
# ============================================================================


class DailyWeatherRequest(LocationRequest):
    """Request model for daily weather forecasts."""

    days: StrictInt = Field(default=7, ge=1, le=16, description="Number of forecast days (1-16)")
    units: UnitChoice = Field(
        default="metric", description="Unit system: metric, imperial, or auto"
    )


# ============================================================================
# Response Models - Components
# ============================================================================


class DailyForecast(BaseModel):
    """Daily forecast data point"""

    date: str = Field(..., description="Provider-intended local calendar date (YYYY-MM-DD)")
    weather: str | None = Field(..., description="Weather description")
    weather_code: int | None = Field(..., description="WMO weather code")
    temperature_max: Measurement = Field(..., description="Maximum temperature")
    temperature_min: Measurement = Field(..., description="Minimum temperature")
    feels_like_max: Measurement = Field(..., description="Maximum apparent temperature")
    feels_like_min: Measurement = Field(..., description="Minimum apparent temperature")
    precipitation_probability_max: Measurement = Field(
        ..., description="Maximum hourly precipitation probability"
    )
    precipitation_total: Measurement = Field(..., description="Total precipitation")
    wind_speed_max: Measurement = Field(..., description="Maximum wind speed")
    wind_gusts_max: Measurement = Field(..., description="Maximum wind gusts")
    wind_direction: WindDirection = Field(..., description="Dominant wind direction")
    sunrise: str | None = Field(..., description="Sunrise time (offset-aware ISO format)")
    sunset: str | None = Field(..., description="Sunset time (offset-aware ISO format)")
    uv_index_max: Measurement = Field(..., description="Maximum UV index")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "date": "2024-01-15",
                "weather": "Partly cloudy",
                "weather_code": 2,
                "temperature_max": {"value": 24.0, "unit": "°C"},
                "temperature_min": {"value": 14.0, "unit": "°C"},
                "feels_like_max": {"value": 23.5, "unit": "°C"},
                "feels_like_min": {"value": 13.0, "unit": "°C"},
                "precipitation_probability_max": {"value": 20, "unit": "%"},
                "precipitation_total": {"value": 0.4, "unit": "mm"},
                "wind_speed_max": {"value": 18.0, "unit": "km/h"},
                "wind_gusts_max": {"value": 30.0, "unit": "km/h"},
                "wind_direction": {"degrees": 245.0, "cardinal": "WSW"},
                "sunrise": "2024-01-15T07:30:00-05:00",
                "sunset": "2024-01-15T17:45:00-05:00",
                "uv_index_max": {"value": 4.5, "unit": "UV index"},
            }
        }
    )


# ============================================================================
# Main Response Model
# ============================================================================


class DailyWeatherResponse(BaseModel):
    """Complete daily weather response"""

    location: str = Field(..., description="Location name")
    country: str = Field(default="", description="Country name")
    coordinates: Coordinates = Field(..., description="Geographic coordinates")
    timezone: str = Field(default="UTC", description="Local timezone")
    requested_days: int = Field(..., ge=1, le=16, description="Requested daily horizon")
    unit_system: UnitSystem = Field(..., description="Effective unit system used")
    retrieved_at: str = Field(..., description="UTC retrieval timestamp (RFC 3339 Z)")
    forecast_source: str = Field(
        default="Open-Meteo model forecast",
        description="Forecast source provenance",
    )
    data_source: str = Field(
        default="Open-Meteo API (https://open-meteo.com)",
        description="Weather data source attribution",
    )
    request_id: str = Field(..., description="Per-call correlation identifier")
    daily_forecast: list[DailyForecast] = Field(
        ..., description="Chronological daily forecast for the requested horizon"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "location": "Tallahassee",
                "country": "United States",
                "coordinates": {"latitude": 30.4383, "longitude": -84.2807},
                "timezone": "America/New_York",
                "requested_days": 7,
                "unit_system": "metric",
                "retrieved_at": "2024-01-15T19:30:00Z",
                "forecast_source": "Open-Meteo model forecast",
                "data_source": "Open-Meteo API (https://open-meteo.com)",
                "request_id": "example-request-id",
                "daily_forecast": [
                    {
                        "date": "2024-01-15",
                        "weather": "Partly cloudy",
                        "weather_code": 2,
                        "temperature_max": {"value": 24.0, "unit": "°C"},
                        "temperature_min": {"value": 14.0, "unit": "°C"},
                        "feels_like_max": {"value": 23.5, "unit": "°C"},
                        "feels_like_min": {"value": 13.0, "unit": "°C"},
                        "precipitation_probability_max": {"value": 20, "unit": "%"},
                        "precipitation_total": {"value": 0.4, "unit": "mm"},
                        "wind_speed_max": {"value": 18.0, "unit": "km/h"},
                        "wind_gusts_max": {"value": 30.0, "unit": "km/h"},
                        "wind_direction": {"degrees": 245.0, "cardinal": "WSW"},
                        "sunrise": "2024-01-15T07:30:00-05:00",
                        "sunset": "2024-01-15T17:45:00-05:00",
                        "uv_index_max": {"value": 4.5, "unit": "UV index"},
                    }
                ],
            }
        }
    )
