"""Fixture-backed size, geocoding, and alert checks."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import socket
import subprocess
import sys
from pathlib import Path
from typing import Any
from unittest.mock import patch

from aiohttp import ClientSession
from fastmcp import Client
from key_value.aio.stores.null import NullStore

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fixture_server import FIXED_NOW_UTC, FIXTURE_LOCATION_NAME, FixtureServer  # noqa: E402

import mcp_weather  # noqa: E402
from mcp_weather.config import AppConfig, WeatherAPIConfig  # noqa: E402
from mcp_weather.geocoding_service import GeocodingService  # noqa: E402
from mcp_weather.server import WeatherMCPServer, WeatherMCPService  # noqa: E402
from mcp_weather.weather_alerts_service import WeatherAlertsService  # noqa: E402
from mcp_weather.weather_service import WeatherService  # noqa: E402

_ORIG_GETADDRINFO = socket.getaddrinfo


def _loopback_only(host: object, *args: Any, **kwargs: Any) -> Any:
    if host not in ("127.0.0.1", "localhost", None, "", b"127.0.0.1"):
        raise OSError(f"blocked non-loopback host in fixture check: {host!r}")
    return _ORIG_GETADDRINFO(host, *args, **kwargs)


async def new_version_hourly(base: str) -> dict[str, object]:
    os.environ["WEATHER_API_URL"] = f"{base}/v1/forecast"
    os.environ["WEATHER_GEOCODING_URL"] = f"{base}/v1/search"
    os.environ["WEATHER_CACHE_BACKEND"] = "none"
    config = AppConfig()
    service = WeatherMCPService(config)
    service.initialize()
    service.weather_service = WeatherService(
        config.weather_api, NullStore(), clock=lambda: FIXED_NOW_UTC
    )
    app = WeatherMCPServer(config.server, service).create_mcp_app()
    async with Client(app) as client:
        result = await client.call_tool(
            "get_hourly_weather", {"location": "Tallahassee, FL, USA"}, raise_on_error=False
        )
    assert result.is_error is False, result.structured_content
    data = result.structured_content
    assert data is not None
    raw = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    hours = data["hourly_forecast"]
    assert len(hours) == 12
    assert data["location"] == FIXTURE_LOCATION_NAME
    return {
        "version": mcp_weather.__version__,
        "bytes": len(raw),
        "count": len(hours),
        "location": data["location"],
        "first_time": hours[0]["time"],
        "last_time": hours[-1]["time"],
        "hourly": [
            {"time": hour["time"], "temperature": hour["temperature"]["value"]} for hour in hours
        ],
    }


def legacy_hourly(legacy_python: str, port: int) -> dict[str, object]:
    script = Path(__file__).resolve().parent / "legacy_client.py"
    proc = subprocess.run(
        [legacy_python, str(script), str(port)],
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )
    data: dict[str, object] = json.loads(proc.stdout)
    assert data["version"] == "0.4.0", data.get("version")
    assert data["count"] == 12
    assert data["location"] == FIXTURE_LOCATION_NAME
    return data


async def alert_case(
    base: str,
    prefix: str,
    expected_status: str,
) -> dict[str, object]:
    config = WeatherAPIConfig(
        geocoding_url=f"{base}/v1/search",
        nws_points_url=f"{base}/{prefix}/points",
        nws_alerts_url=f"{base}/{prefix}/alerts/active",
        nws_user_agent="mcp-weather/0.5.0 fixture-check",
    )
    geocoding = GeocodingService(config.geocoding_url, NullStore())
    service = WeatherAlertsService(config, geocoding, clock=lambda: FIXED_NOW_UTC)
    async with ClientSession() as session:
        result = await service.get_weather_alerts(session, "Tallahassee, FL, USA")
    assert result.status == expected_status, result.model_dump()
    return {
        "prefix": prefix,
        "status": result.status,
        "alerts_count": None if result.alerts is None else len(result.alerts),
        "coverage_supported": result.coverage.supported,
        "office": result.coverage.office,
        "timezone": result.timezone,
        "request_id": result.request_id,
        "alerts": []
        if result.alerts is None
        else [
            {
                "id": alert.id,
                "event": alert.event,
                "severity": alert.severity,
                "urgency": alert.urgency,
                "onset": alert.onset,
                "ends": alert.ends,
                "expires": alert.expires,
                "source_url": alert.source_url,
                "source_id": alert.source_id,
            }
            for alert in result.alerts
        ],
    }


async def run(legacy_python: str) -> dict[str, Any]:
    assert mcp_weather.__version__ == "0.5.0", mcp_weather.__version__
    with FixtureServer() as fixture, patch("socket.getaddrinfo", side_effect=_loopback_only):
        base = fixture.base_url

        fixture.requests.clear()
        new_result = await new_version_hourly(base)
        new_requests = list(fixture.requests)
        assert new_result["version"] == "0.5.0"
        assert [req["path"] for req in new_requests] == ["/v1/search", "/v1/forecast"]
        assert new_requests[0]["query"]["name"] == ["Tallahassee"]
        assert new_requests[0]["query"]["count"] == ["10"]
        new_forecast_query = new_requests[1]["query"]
        assert new_forecast_query["latitude"] == ["30.4383"]
        assert new_forecast_query["longitude"] == ["-84.2807"]
        assert new_forecast_query["timezone"] == ["America/New_York"]
        assert new_forecast_query["timeformat"] == ["unixtime"]
        assert new_forecast_query["forecast_hours"] == ["14"]
        assert "forecast_days" not in new_forecast_query
        assert new_forecast_query["temperature_unit"] == ["celsius"]
        assert new_forecast_query["wind_speed_unit"] == ["kmh"]
        assert new_forecast_query["precipitation_unit"] == ["mm"]

        fixture.requests.clear()
        legacy_result = legacy_hourly(legacy_python, fixture.port)
        legacy_requests = list(fixture.requests)
        assert [req["path"] for req in legacy_requests] == ["/v1/search", "/v1/forecast"]
        assert legacy_requests[0]["query"]["name"] == ["Tallahassee"]
        assert legacy_requests[0]["query"]["count"] == ["10"]
        legacy_forecast_query = legacy_requests[1]["query"]
        assert legacy_forecast_query["latitude"] == ["30.4383"]
        assert legacy_forecast_query["longitude"] == ["-84.2807"]
        assert legacy_forecast_query["timezone"] == ["America/New_York"]
        assert legacy_forecast_query["forecast_days"] == ["1"]
        assert "timeformat" not in legacy_forecast_query
        assert legacy_forecast_query["temperature_unit"] == ["celsius"]
        assert legacy_forecast_query["wind_speed_unit"] == ["kmh"]
        assert legacy_forecast_query["precipitation_unit"] == ["mm"]

        new_hours = new_result["hourly"]
        legacy_hours = legacy_result["hourly"]
        assert isinstance(new_hours, list) and isinstance(legacy_hours, list)
        assert [hour["time"][:19] for hour in new_hours] == [hour["time"] for hour in legacy_hours]
        assert [hour["temperature"] for hour in new_hours] == [
            hour["temperature"] for hour in legacy_hours
        ]

        new_bytes = int(new_result["bytes"])
        legacy_bytes = int(legacy_result["bytes"])
        ratio = round(new_bytes / legacy_bytes, 3)
        size_ok = new_bytes <= 4 * legacy_bytes
        assert size_ok, f"new hourly bytes {new_bytes} exceed 4x v0.4.0 {legacy_bytes}"

        multi = await alert_case(base, "nws", "success")
        assert multi["alerts_count"] == 2
        multi_alerts = multi["alerts"]
        assert isinstance(multi_alerts, list)
        assert [alert["id"] for alert in multi_alerts] == [
            "fixture-alert-2",
            "fixture-alert-1",
        ]
        assert multi["coverage_supported"] is True
        assert multi["office"] == "TAE"
        assert multi_alerts[1]["onset"] == "2026-12-23T06:00:00-05:00"
        assert multi_alerts[1]["ends"] == "2026-12-24T06:00:00-05:00"
        assert multi_alerts[1]["expires"] == "2026-12-23T12:00:00-05:00"
        assert multi_alerts[0]["source_url"] == "https://example.test/alerts/fixture-alert-2"
        assert multi_alerts[0]["source_id"] == "urn:fixture:alert-2"

        empty = await alert_case(base, "nws-empty", "success")
        assert empty["alerts_count"] == 0
        assert empty["alerts"] == []

        unsupported = await alert_case(base, "nws-unsupported", "unsupported")
        assert unsupported["alerts_count"] is None
        assert unsupported["coverage_supported"] is False
        assert unsupported["timezone"] == "America/New_York"

        unavailable = await alert_case(base, "nws-unavailable", "unavailable")
        assert unavailable["alerts_count"] is None
        assert unavailable["coverage_supported"] is None

        oversize = await alert_case(base, "nws-oversize", "unavailable")
        assert oversize["alerts_count"] is None
        assert oversize["coverage_supported"] is True
        assert oversize["office"] == "TAE"

        return {
            "fixture_requests_new": len(new_requests),
            "fixture_requests_legacy": len(legacy_requests),
            "new_hourly": {key: value for key, value in new_result.items() if key != "hourly"},
            "legacy_hourly": {
                key: value for key, value in legacy_result.items() if key != "hourly"
            },
            "size_ratio": ratio,
            "size_ok": size_ok,
            "alert_cases": {
                "multi": multi,
                "empty": empty,
                "unsupported": unsupported,
                "unavailable": unavailable,
                "oversize": oversize,
            },
        }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--legacy-python", required=True)
    args = parser.parse_args()
    print(json.dumps(asyncio.run(run(args.legacy_python)), indent=2))


if __name__ == "__main__":
    main()
