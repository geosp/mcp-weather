"""Fixture-backed size, geocoding, and alert checks."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from aiohttp import ClientSession
from fastmcp import Client
from key_value.aio.stores.null import NullStore

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fixture_server import FIXED_NOW_UTC, FIXTURE_LOCATION_NAME, FixtureServer  # noqa: E402

from mcp_weather.config import AppConfig, WeatherAPIConfig  # noqa: E402
from mcp_weather.geocoding_service import GeocodingService  # noqa: E402
from mcp_weather.server import WeatherMCPServer, WeatherMCPService  # noqa: E402
from mcp_weather.weather_alerts_service import WeatherAlertsService  # noqa: E402


async def new_version_hourly(base: str) -> dict[str, object]:
    os.environ["WEATHER_API_URL"] = f"{base}/v1/forecast"
    os.environ["WEATHER_GEOCODING_URL"] = f"{base}/v1/search"
    config = AppConfig()
    service = WeatherMCPService(config)
    service.initialize()
    assert service.weather_service is not None
    service.weather_service._clock = lambda: FIXED_NOW_UTC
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
        "bytes": len(raw),
        "count": len(hours),
        "location": data["location"],
        "first_time": hours[0]["time"],
        "last_time": hours[-1]["time"],
    }


def legacy_hourly(legacy_python: str, port: int) -> dict[str, object]:
    script = Path(__file__).resolve().parent / "legacy_client.py"
    proc = subprocess.run(
        [legacy_python, str(script), str(port)],
        check=True,
        capture_output=True,
        text=True,
    )
    data: dict[str, object] = json.loads(proc.stdout)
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


async def run(legacy_python: str | None) -> dict[str, Any]:
    with FixtureServer() as fixture:
        base = fixture.base_url
        fixture.requests.clear()
        new_result = await new_version_hourly(base)
        new_requests = list(fixture.requests)
        assert any(req["path"] == "/v1/search" for req in new_requests)
        assert any(req["path"] == "/v1/forecast" for req in new_requests)
        assert new_result["location"] == FIXTURE_LOCATION_NAME

        legacy_result: dict[str, object] | None = None
        legacy_requests: list[dict[str, Any]] = []
        if legacy_python:
            fixture.requests.clear()
            legacy_result = legacy_hourly(legacy_python, fixture.port)
            legacy_requests = list(fixture.requests)
            assert any(req["path"] == "/v1/search" for req in legacy_requests)
            assert any(req["path"] == "/v1/forecast" for req in legacy_requests)
            assert legacy_result["location"] == FIXTURE_LOCATION_NAME

        size_ok = None
        ratio = None
        if legacy_result is not None:
            new_bytes = int(new_result["bytes"])
            legacy_bytes = int(legacy_result["bytes"])
            ratio = round(new_bytes / legacy_bytes, 3)
            size_ok = new_bytes <= 4 * legacy_bytes
            assert size_ok, f"new hourly bytes {new_bytes} exceed 4x v0.4.0 {legacy_bytes}"

        multi = await alert_case(base, "nws", "success")
        assert multi["alerts_count"] == 2
        multi_alerts = multi["alerts"]
        assert isinstance(multi_alerts, list)
        assert [alert["id"] for alert in multi_alerts] == ["fixture-alert-2", "fixture-alert-1"]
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
            "new_hourly": new_result,
            "legacy_hourly": legacy_result,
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
    parser.add_argument("--legacy-python", default=None)
    args = parser.parse_args()
    print(json.dumps(asyncio.run(run(args.legacy_python)), indent=2))


if __name__ == "__main__":
    main()
