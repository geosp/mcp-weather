"""
Location data record used for geocoding results and caching.
"""

from datetime import datetime
from typing import Any

from mcp_weather.shared.models import Coordinates, LocationInfo


class LocationData:
    """
    Represents location data with coordinates and metadata

    Used for geocoding results and caching.
    """

    def __init__(
        self,
        latitude: float,
        longitude: float,
        name: str,
        country: str = "",
        timezone: str = "auto",
        cached_at: datetime | None = None,
        country_code: str | None = None,
    ):
        if cached_at is not None and not isinstance(cached_at, datetime):
            raise TypeError("cached_at must be a datetime")
        location = LocationInfo(
            name=name,
            country=country,
            country_code=country_code,
            coordinates=Coordinates(latitude=latitude, longitude=longitude),
            timezone=timezone,
        )
        self.latitude = location.coordinates.latitude
        self.longitude = location.coordinates.longitude
        self.name = location.name
        self.country = location.country
        self.country_code = location.country_code
        self.timezone = location.timezone
        self.cached_at = cached_at or datetime.now()

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "name": self.name,
            "country": self.country,
            "country_code": self.country_code,
            "timezone": self.timezone,
            "cached_at": self.cached_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LocationData":
        """Create from dictionary (JSON deserialization)"""
        cached_at = None
        if "cached_at" in data:
            try:
                cached_at = datetime.fromisoformat(data["cached_at"])
            except (ValueError, TypeError):
                cached_at = datetime.now()

        return cls(
            latitude=data["latitude"],
            longitude=data["longitude"],
            name=data["name"],
            country=data.get("country", ""),
            country_code=data.get("country_code"),
            timezone=data.get("timezone", "auto"),
            cached_at=cached_at,
        )
