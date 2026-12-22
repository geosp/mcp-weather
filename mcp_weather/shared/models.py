"""
Shared models for Weather MCP Server

Defines common model components used across multiple features.
"""

from pydantic import BaseModel, ConfigDict, Field, field_validator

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

    latitude: float = Field(..., allow_inf_nan=False, description="Latitude in decimal degrees")
    longitude: float = Field(..., allow_inf_nan=False, description="Longitude in decimal degrees")

    @field_validator("latitude", "longitude", mode="before")
    @classmethod
    def reject_bool(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("Coordinates must be finite numbers")
        return value

    model_config = ConfigDict(
        json_schema_extra={"example": {"latitude": 30.4383, "longitude": -84.2807}}
    )


class LocationInfo(BaseModel):
    """Location information"""

    name: str = Field(..., description="Location name")
    country: str = Field(default="", description="Country name")
    coordinates: Coordinates = Field(..., description="Geographic coordinates")
    timezone: str = Field(default="UTC", description="Timezone identifier")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Tallahassee",
                "country": "United States",
                "coordinates": {"latitude": 30.4383, "longitude": -84.2807},
                "timezone": "America/New_York",
            }
        }
    )


class LocationRequest(BaseModel):
    """Request model for a location name"""

    location: str = Field(
        ...,
        description=(
            "City name or 'City, Country' format (e.g., 'Tallahassee', 'Vancouver, Canada')"
        ),
        min_length=1,
        max_length=100,
        examples=["Tallahassee", "New York", "London, UK", "Vancouver, Canada", "Tokyo, Japan"],
    )

    @field_validator("location")
    @classmethod
    def validate_location(cls, v: str) -> str:
        """Validate and sanitize location input"""
        v = v.strip()
        if not v:
            raise ValueError("Location cannot be empty or only whitespace")
        return v

    model_config = ConfigDict(json_schema_extra={"example": {"location": "Vancouver, Canada"}})
