"""
Weather alerts service for authoritative US National Weather Service alerts.

Verifies NWS point coverage and retrieves active alerts with explicit typed
availability states, bounded requests, safe logging, and deterministic ordering.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout
from fastmcp.exceptions import ToolError
from pydantic import ValidationError

from mcp_weather.config import WeatherAPIConfig
from mcp_weather.features.weather_alerts.models import (
    ALERT_PROVIDER,
    AlertCoverage,
    AlertStatus,
    WeatherAlert,
    WeatherAlertsRequest,
    WeatherAlertsResponse,
)
from mcp_weather.geocoding_service import GeocodingService
from mcp_weather.location_data import LocationData
from mcp_weather.shared.correlation import correlation_log, request_context
from mcp_weather.shared.http_utils import MalformedProviderPayloadError, read_provider_json
from mcp_weather.shared.models import Coordinates
from mcp_weather.shared.time_utils import ensure_utc, format_utc, parse_zoneinfo, utc_now

logger = logging.getLogger(__name__)

NWS_ACCEPT = "application/geo+json"
NWS_REQUEST_TOTAL_TIMEOUT = 10.0
NWS_REQUEST_CONNECT_TIMEOUT = 5.0
NWS_OVERALL_DEADLINE_SECONDS = 15.0
INVALID_POINT_PROBLEM_TYPE = "https://api.weather.gov/problems/InvalidPoint"

_SEVERITY_RANKS: dict[str, int] = {
    "extreme": 0,
    "severe": 1,
    "moderate": 2,
    "minor": 3,
}
_URGENCY_RANKS: dict[str, int] = {
    "immediate": 0,
    "expected": 1,
    "future": 2,
    "past": 3,
}


def _header_value(headers: object, name: str) -> str | None:
    if not isinstance(headers, Mapping):
        return None
    for key, value in headers.items():
        if isinstance(key, str) and key.lower() == name.lower():
            return value if isinstance(value, str) else None
    return None


def _is_media_type(content_type: str | None, expected: str) -> bool:
    if not isinstance(content_type, str):
        return False
    return content_type.split(";", 1)[0].strip().lower() == expected.lower()


def _is_valid_invalid_point(
    http_status: int,
    content_type: str | None,
    data: Mapping[str, Any] | None,
) -> bool:
    if http_status not in (400, 404):
        return False
    if not _is_media_type(content_type, "application/problem+json"):
        return False
    if not isinstance(data, Mapping):
        return False
    if data.get("type") != INVALID_POINT_PROBLEM_TYPE:
        return False
    status_value = data.get("status")
    if isinstance(status_value, bool) or not isinstance(status_value, int):
        return False
    return status_value == http_status


def _points_properties(data: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(data, dict) or data.get("type") != "Feature":
        raise MalformedProviderPayloadError("NWS points response must be a Feature")
    properties = data.get("properties")
    if not isinstance(properties, dict):
        raise MalformedProviderPayloadError("NWS points properties must be an object")
    return properties


def _metadata_str(value: object) -> str | None:
    if isinstance(value, str) and value:
        return value
    return None


def _metadata_timezone(value: object) -> str | None:
    if isinstance(value, str) and parse_zoneinfo(value) is not None:
        return value
    return None


def _optional_alert_str(properties: Mapping[str, Any], key: str) -> str | None:
    value = properties.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise MalformedProviderPayloadError(f"alert field {key} must be a string")
    return value


def _non_empty_id(value: object, field: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise MalformedProviderPayloadError(f"{field} must be a string")
    return value if value.strip() else None


def _classification_key(value: str | None, known: Mapping[str, int]) -> tuple[int, str]:
    if value is None:
        return (4, "")
    normalized = value.casefold()
    if normalized in ("", "unknown"):
        return (4, "")
    if normalized in known:
        return (known[normalized], "")
    return (5, normalized)


def _alert_sort_key(
    item: tuple[int, WeatherAlert],
) -> tuple[tuple[int, str], tuple[int, str], str, int]:
    index, alert = item
    return (
        _classification_key(alert.severity, _SEVERITY_RANKS),
        _classification_key(alert.urgency, _URGENCY_RANKS),
        alert.id.casefold(),
        index,
    )


def _map_alert(feature: Mapping[str, Any], properties: Mapping[str, Any]) -> WeatherAlert:
    properties_id = _non_empty_id(properties.get("id"), "alert properties.id")
    feature_id_value = feature.get("id")
    feature_id = (
        feature_id_value if isinstance(feature_id_value, str) and feature_id_value.strip() else None
    )
    alert_id: str | None
    if properties_id is not None:
        alert_id = properties_id
    else:
        alert_id = _non_empty_id(feature_id_value, "alert feature.id")
    if alert_id is None:
        raise MalformedProviderPayloadError("alert is missing id")

    at_id = _optional_alert_str(properties, "@id")
    source_id = at_id if at_id is not None and at_id.strip() else feature_id
    return WeatherAlert(
        id=alert_id,
        event=_optional_alert_str(properties, "event"),
        severity=_optional_alert_str(properties, "severity"),
        urgency=_optional_alert_str(properties, "urgency"),
        certainty=_optional_alert_str(properties, "certainty"),
        headline=_optional_alert_str(properties, "headline"),
        description=_optional_alert_str(properties, "description"),
        instruction=_optional_alert_str(properties, "instruction"),
        area_desc=_optional_alert_str(properties, "areaDesc"),
        status=_optional_alert_str(properties, "status"),
        message_type=_optional_alert_str(properties, "messageType"),
        sent=_optional_alert_str(properties, "sent"),
        effective=_optional_alert_str(properties, "effective"),
        onset=_optional_alert_str(properties, "onset"),
        ends=_optional_alert_str(properties, "ends"),
        expires=_optional_alert_str(properties, "expires"),
        sender_name=_optional_alert_str(properties, "senderName"),
        source_url=_optional_alert_str(properties, "web"),
        source_id=source_id,
    )


def _parse_alerts(data: dict[str, Any] | None) -> list[WeatherAlert]:
    if not isinstance(data, dict):
        raise MalformedProviderPayloadError("NWS alerts response must be an object")
    if data.get("type") != "FeatureCollection":
        raise MalformedProviderPayloadError("NWS alerts response must be a FeatureCollection")
    features = data.get("features")
    if not isinstance(features, list):
        raise MalformedProviderPayloadError("NWS alerts features must be a list")

    alerts: list[WeatherAlert] = []
    for feature in features:
        if not isinstance(feature, dict):
            raise MalformedProviderPayloadError("NWS alert feature must be an object")
        if feature.get("type") != "Feature":
            raise MalformedProviderPayloadError("NWS alert feature must be a Feature")
        properties = feature.get("properties")
        if not isinstance(properties, dict):
            raise MalformedProviderPayloadError("NWS alert properties must be an object")
        alerts.append(_map_alert(feature, properties))

    sorted_alerts = [alert for _, alert in sorted(enumerate(alerts), key=_alert_sort_key)]
    return sorted_alerts


class WeatherAlertsService:
    """Handles NWS point verification and active alert retrieval."""

    def __init__(
        self,
        api_config: WeatherAPIConfig,
        geocoding_service: GeocodingService,
        clock: Callable[[], datetime] | None = None,
    ):
        self.alerts_url = api_config.nws_alerts_url
        self.points_url = api_config.nws_points_url
        self.user_agent = api_config.nws_user_agent
        self.geocoding_service = geocoding_service
        self._clock = clock or utc_now

    def _request_timeout(self) -> ClientTimeout:
        return ClientTimeout(
            total=NWS_REQUEST_TOTAL_TIMEOUT,
            connect=NWS_REQUEST_CONNECT_TIMEOUT,
        )

    def _headers(self) -> dict[str, str]:
        return {"User-Agent": self.user_agent, "Accept": NWS_ACCEPT}

    async def _nws_json(
        self,
        session: ClientSession,
        url: str,
        params: Mapping[str, str] | None = None,
    ) -> tuple[int, str | None, dict[str, Any] | None]:
        async with session.get(
            url,
            params=params,
            headers=self._headers(),
            timeout=self._request_timeout(),
        ) as response:
            status = response.status
            content_type = _header_value(getattr(response, "headers", None), "Content-Type")
            data = None
            if status == 200 or status in (400, 404):
                data = await read_provider_json(response)
            return status, content_type, data

    def _build_response(
        self,
        location_data: LocationData,
        request_id: str,
        status: AlertStatus,
        alerts: list[WeatherAlert] | None,
        coverage: AlertCoverage,
        timezone: str | None,
    ) -> WeatherAlertsResponse:
        response = WeatherAlertsResponse(
            location=location_data.name,
            country=location_data.country,
            coordinates=Coordinates(
                latitude=location_data.latitude,
                longitude=location_data.longitude,
            ),
            timezone=timezone,
            provider=ALERT_PROVIDER,
            coverage=coverage,
            retrieved_at=format_utc(ensure_utc(self._clock())),
            status=status,
            alerts=alerts,
            request_id=request_id,
        )
        correlation_log(
            logger,
            logging.INFO,
            f"Alert lookup for {location_data.name} completed with status={status}",
        )
        return response

    async def get_weather_alerts(
        self,
        session: ClientSession,
        location: str,
    ) -> WeatherAlertsResponse:
        try:
            request = WeatherAlertsRequest(location=location)
        except ValidationError:
            raise ToolError("Invalid location") from None

        with request_context() as request_id:
            correlation_log(logger, logging.INFO, f"Fetching NWS alerts for: {request.location}")
            location_data = await self.geocoding_service.get_location_coordinates(
                session, request.location, use_cache=False
            )
            fallback_timezone = (
                location_data.timezone
                if parse_zoneinfo(location_data.timezone) is not None
                else None
            )
            resolved_timezone = fallback_timezone
            office: str | None = None
            forecast_zone: str | None = None
            county: str | None = None
            phase = "points"
            points_url = (
                f"{self.points_url.rstrip('/')}/{location_data.latitude},{location_data.longitude}"
            )

            try:
                async with asyncio.timeout(NWS_OVERALL_DEADLINE_SECONDS):
                    points_status, points_content_type, points_data = await self._nws_json(
                        session, points_url
                    )
                    if points_status == 200:
                        properties = _points_properties(points_data)
                        office = _metadata_str(properties.get("cwa"))
                        forecast_zone = _metadata_str(properties.get("forecastZone"))
                        county = _metadata_str(properties.get("county"))
                        point_timezone = _metadata_timezone(properties.get("timeZone"))
                        if point_timezone is not None:
                            resolved_timezone = point_timezone
                        coverage = AlertCoverage(
                            supported=True,
                            office=office,
                            forecast_zone=forecast_zone,
                            county=county,
                        )
                        phase = "alerts"
                        alerts_status, _, alerts_data = await self._nws_json(
                            session,
                            self.alerts_url,
                            params={
                                "point": (f"{location_data.latitude},{location_data.longitude}")
                            },
                        )
                        if alerts_status != 200:
                            correlation_log(
                                logger,
                                logging.WARNING,
                                "NWS alerts request returned non-200 status",
                                status=alerts_status,
                            )
                            return self._build_response(
                                location_data,
                                request_id,
                                "unavailable",
                                None,
                                coverage,
                                resolved_timezone,
                            )
                        alerts = _parse_alerts(alerts_data)
                        return self._build_response(
                            location_data,
                            request_id,
                            "success",
                            alerts,
                            coverage,
                            resolved_timezone,
                        )

                    if points_status in (400, 404):
                        if _is_valid_invalid_point(points_status, points_content_type, points_data):
                            return self._build_response(
                                location_data,
                                request_id,
                                "unsupported",
                                None,
                                AlertCoverage(supported=False),
                                fallback_timezone,
                            )
                        correlation_log(
                            logger,
                            logging.WARNING,
                            "NWS points request returned non-200 status",
                            status=points_status,
                        )
                        return self._build_response(
                            location_data,
                            request_id,
                            "unavailable",
                            None,
                            AlertCoverage(supported=None),
                            fallback_timezone,
                        )

                    correlation_log(
                        logger,
                        logging.WARNING,
                        "NWS points request returned non-200 status",
                        status=points_status,
                    )
                    return self._build_response(
                        location_data,
                        request_id,
                        "unavailable",
                        None,
                        AlertCoverage(supported=None),
                        fallback_timezone,
                    )
            except (ClientError, TimeoutError, MalformedProviderPayloadError) as exc:
                correlation_log(
                    logger,
                    logging.WARNING,
                    "NWS alert lookup failed",
                    error_type=type(exc).__name__,
                )
                supported = True if phase == "alerts" else None
                coverage = AlertCoverage(
                    supported=supported,
                    office=office,
                    forecast_zone=forecast_zone,
                    county=county,
                )
                timezone = resolved_timezone if phase == "alerts" else fallback_timezone
                return self._build_response(
                    location_data,
                    request_id,
                    "unavailable",
                    None,
                    coverage,
                    timezone,
                )
