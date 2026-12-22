"""
Shared models for Weather MCP Server

Defines common model components used across multiple features.
"""

from pydantic import BaseModel, ConfigDict, Field

# ============================================================================
# Common Components
# ============================================================================


class Measurement(BaseModel):
    """Generic measurement with value and unit"""

    value: float | None = Field(None, description="Measurement value")
    unit: str = Field(..., description="Unit of measurement")

    model_config = ConfigDict(json_schema_extra={"example": {"value": 22.5, "unit": "°C"}})


class WindData(BaseModel):
    """Wind information"""

    speed: float | None = Field(None, description="Wind speed")
    direction_degrees: float | None = Field(None, description="Wind direction in degrees")
    direction: str | None = Field(None, description="Cardinal direction (N, NE, E, etc.)")
    unit: str = Field(default="km/h", description="Speed unit")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "speed": 15.3,
                "direction_degrees": 245.0,
                "direction": "WSW",
                "unit": "km/h",
            }
        }
    )


class Coordinates(BaseModel):
    """Geographic coordinates"""

    latitude: float = Field(..., description="Latitude in decimal degrees")
    longitude: float = Field(..., description="Longitude in decimal degrees")

    model_config = ConfigDict(
        json_schema_extra={"example": {"latitude": 30.4383, "longitude": -84.2807}}
    )
