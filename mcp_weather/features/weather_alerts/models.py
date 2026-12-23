"""
Models for the Weather Alerts feature

Defines request and response models for authoritative NWS weather alerts.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from mcp_weather.shared.models import Coordinates, LocationRequest

ALERT_PROVIDER: Literal["NWS"] = "NWS"
AlertScope = Literal[
    "US National Weather Service active alerts by point (county and forecast zones); "
    "not exhaustive of all official products"
]
ALERT_COVERAGE_SCOPE: AlertScope = (
    "US National Weather Service active alerts by point (county and forecast zones); "
    "not exhaustive of all official products"
)

AlertStatus = Literal["success", "unavailable", "unsupported"]


class WeatherAlertsRequest(LocationRequest):
    """Request model for active weather alerts."""


class AlertCoverage(BaseModel):
    """Alert provider coverage for a resolved location."""

    provider: Literal["NWS"] = Field(default="NWS", description="Alert provider")
    scope: AlertScope = Field(
        default=ALERT_COVERAGE_SCOPE, description="Coverage scope description"
    )
    supported: bool | None = Field(
        ..., description="True when NWS point support was verified, false for invalid point"
    )
    office: str | None = Field(default=None, description="NWS Weather Forecast Office (cwa)")
    forecast_zone: str | None = Field(default=None, description="NWS forecast zone identifier")
    county: str | None = Field(default=None, description="NWS county identifier")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "provider": "NWS",
                "scope": ALERT_COVERAGE_SCOPE,
                "supported": True,
                "office": "TAE",
                "forecast_zone": "FLZ017",
                "county": "FLC073",
            }
        }
    )


class WeatherAlert(BaseModel):
    """One active NWS alert preserved from the provider payload."""

    id: str = Field(..., description="Alert identifier (properties.id else feature id)")
    event: str | None = Field(..., description="Alert event name")
    severity: str | None = Field(..., description="Provider severity classification")
    urgency: str | None = Field(..., description="Provider urgency classification")
    certainty: str | None = Field(..., description="Provider certainty classification")
    headline: str | None = Field(..., description="Official alert headline")
    description: str | None = Field(..., description="Official alert description")
    instruction: str | None = Field(..., description="Official safety instructions")
    area_desc: str | None = Field(..., description="Affected area description")
    status: str | None = Field(..., description="Provider alert status")
    message_type: str | None = Field(..., description="Provider message type")
    sent: str | None = Field(..., description="Provider sent timestamp")
    effective: str | None = Field(..., description="Provider effective timestamp")
    onset: str | None = Field(..., description="Provider onset timestamp")
    ends: str | None = Field(..., description="Expected event end timestamp")
    expires: str | None = Field(..., description="Information expiry timestamp")
    sender_name: str | None = Field(..., description="Issuing authority name")
    source_url: str | None = Field(..., description="Provider web URL")
    source_id: str | None = Field(..., description="Provider source identifier")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "https://api.weather.gov/alerts/urn:oid:example",
                "event": "Flood Watch",
                "severity": "Severe",
                "urgency": "Future",
                "certainty": "Possible",
                "headline": "Flood Watch issued for example area",
                "description": "Official provider description.",
                "instruction": "Official provider instructions.",
                "area_desc": "Example County",
                "status": "Actual",
                "message_type": "Alert",
                "sent": "2026-12-22T12:00:00-05:00",
                "effective": "2026-12-22T12:00:00-05:00",
                "onset": "2026-12-23T06:00:00-05:00",
                "ends": "2026-12-24T06:00:00-05:00",
                "expires": "2026-12-23T12:00:00-05:00",
                "sender_name": "NWS Tallahassee FL",
                "source_url": "https://api.weather.gov/alerts/urn:oid:example",
                "source_id": "urn:oid:example",
            }
        }
    )


class WeatherAlertsResponse(BaseModel):
    """Typed active weather alerts result with explicit availability state."""

    location: str = Field(..., description="Resolved location name")
    country: str = Field(default="", description="Country name")
    coordinates: Coordinates = Field(..., description="Geographic coordinates")
    timezone: str | None = Field(..., description="Resolved IANA timezone, if available")
    provider: Literal["NWS"] = Field(default="NWS", description="Alert provider")
    coverage: AlertCoverage = Field(..., description="Provider coverage for this location")
    retrieved_at: str = Field(..., description="UTC retrieval timestamp (RFC 3339 Z)")
    status: AlertStatus = Field(..., description="Alert availability status")
    alerts: list[WeatherAlert] | None = Field(
        ..., description="Ordered active alerts for success, null otherwise"
    )
    request_id: str = Field(..., description="Per-call correlation identifier")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "location": "Tallahassee",
                "country": "United States",
                "coordinates": {"latitude": 30.4383, "longitude": -84.2807},
                "timezone": "America/New_York",
                "provider": "NWS",
                "coverage": {
                    "provider": "NWS",
                    "scope": ALERT_COVERAGE_SCOPE,
                    "supported": True,
                    "office": "TAE",
                    "forecast_zone": "FLZ017",
                    "county": "FLC073",
                },
                "retrieved_at": "2026-12-22T17:00:00Z",
                "status": "success",
                "alerts": [],
                "request_id": "example-request-id",
            }
        }
    )
