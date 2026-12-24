"""
Models for the geocoding feature
"""

from pydantic import BaseModel, Field

from mcp_weather.shared.models import Coordinates, LocationRequest


class GeocodingRequest(LocationRequest):
    """Request model for geocoding a location"""


class GeocodingResponse(BaseModel):
    """Response model for geocoded location data"""

    location: str = Field(..., description="Resolved location name")
    country: str = Field(..., description="Country where the location is situated")
    coordinates: Coordinates = Field(..., description="Latitude and longitude coordinates")
    timezone: str = Field(..., description="Timezone identifier for the location")
    request_id: str = Field(..., description="Per-call correlation identifier")
