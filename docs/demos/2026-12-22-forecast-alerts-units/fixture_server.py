"""Local frozen fixture server for deterministic Open-Meteo and NWS demo checks."""

from __future__ import annotations

import contextlib
import json
import threading
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

FIXED_NOW_UTC = datetime(2026, 12, 22, 15, 0, tzinfo=UTC)
FIXTURE_LOCATION_NAME = "Fixture Tallahassee"
FIXED_GEOCODING_RESULT = {
    "id": 4174715,
    "name": FIXTURE_LOCATION_NAME,
    "latitude": 30.4383,
    "longitude": -84.2807,
    "elevation": 62.0,
    "feature_code": "PPLA",
    "country_code": "US",
    "country": "United States",
    "admin1": "Florida",
    "admin2": "Leon County",
    "timezone": "America/New_York",
    "population": 196169,
}
CAP_BYTES = 2 * 1024 * 1024


def _base_hours() -> list[datetime]:
    tz = ZoneInfo("America/New_York")
    start = datetime(2026, 12, 22, 9, 0, tzinfo=tz)
    return [start + timedelta(hours=i) for i in range(13)]


def _base_dataset() -> dict[str, list[Any]]:
    hours = _base_hours()
    count = len(hours)
    temperatures = [20.5 + i * 0.5 for i in range(count)]
    return {
        "hours": hours,
        "temperature_2m": temperatures,
        "apparent_temperature": [value - 0.8 for value in temperatures],
        "relative_humidity_2m": [65.0 - i for i in range(count)],
        "precipitation_probability": [10 + i for i in range(count)],
        "precipitation": [0.0, 0.0, 0.1, 0.2, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "rain": [0.0, 0.0, 0.1, 0.2, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "showers": [0.0] * count,
        "snowfall": [0.0] * count,
        "snow_depth": [0.0] * count,
        "weather_code": [2, 2, 3, 0, 1, 2, 3, 45, 2, 1, 0, 2, 3],
        "is_day": [1] * count,
        "wind_speed_10m": [10.0 + i * 0.7 for i in range(count)],
        "wind_gusts_10m": [18.0 + i * 0.9 for i in range(count)],
        "wind_direction_10m": [240.0 + i for i in range(count)],
        "cloud_cover": [20.0 + i for i in range(count)],
        "uv_index": [3.2 - i * 0.1 for i in range(count)],
    }


def _current_values() -> dict[str, Any]:
    return {
        "temperature_2m": 21.0,
        "apparent_temperature": 20.2,
        "relative_humidity_2m": 65.0,
        "precipitation": 0.0,
        "rain": 0.0,
        "showers": 0.0,
        "snowfall": 0.0,
        "snow_depth": 0.0,
        "weather_code": 2,
        "is_day": 1,
        "wind_speed_10m": 15.3,
        "wind_gusts_10m": 24.0,
        "wind_direction_10m": 245.0,
        "cloud_cover": 20.0,
        "uv_index": 3.2,
    }


def _metric_payload() -> dict[str, Any]:
    dataset = _base_dataset()
    hours = dataset.pop("hours")
    epochs = [int(hour.astimezone(UTC).timestamp()) for hour in hours]
    return {
        "latitude": 30.4383,
        "longitude": -84.2807,
        "timezone": "America/New_York",
        "utc_offset_seconds": -18000,
        "current_units": {
            "time": "unixtime",
            "temperature_2m": "°C",
            "apparent_temperature": "°C",
            "relative_humidity_2m": "%",
            "precipitation": "mm",
            "rain": "mm",
            "showers": "mm",
            "snowfall": "cm",
            "snow_depth": "m",
            "weather_code": "wmo code",
            "is_day": "",
            "wind_speed_10m": "km/h",
            "wind_gusts_10m": "km/h",
            "wind_direction_10m": "°",
            "cloud_cover": "%",
            "uv_index": "",
        },
        "current": {"time": int(FIXED_NOW_UTC.timestamp()), **_current_values()},
        "hourly_units": {
            "time": "unixtime",
            "temperature_2m": "°C",
            "apparent_temperature": "°C",
            "relative_humidity_2m": "%",
            "precipitation_probability": "%",
            "precipitation": "mm",
            "rain": "mm",
            "showers": "mm",
            "snowfall": "cm",
            "snow_depth": "m",
            "weather_code": "wmo code",
            "is_day": "",
            "wind_speed_10m": "km/h",
            "wind_gusts_10m": "km/h",
            "wind_direction_10m": "°",
            "cloud_cover": "%",
            "uv_index": "",
        },
        "hourly": {"time": epochs, **dataset},
    }


def _legacy_payload() -> dict[str, Any]:
    dataset = _base_dataset()
    hours = dataset.pop("hours")[1:]  # same 10:00-21:00 local hours as the new boundary window
    current = _current_values()
    return {
        "timezone": "America/New_York",
        "current": {
            "time": hours[0].strftime("%Y-%m-%dT%H:%M:%S"),
            "temperature_2m": current["temperature_2m"],
            "apparent_temperature": current["apparent_temperature"],
            "relative_humidity_2m": current["relative_humidity_2m"],
            "precipitation": current["precipitation"],
            "weather_code": current["weather_code"],
            "wind_speed_10m": current["wind_speed_10m"],
            "wind_direction_10m": current["wind_direction_10m"],
        },
        "hourly": {
            "time": [hour.strftime("%Y-%m-%dT%H:%M:%S") for hour in hours],
            "temperature_2m": dataset["temperature_2m"][1:],
            "precipitation_probability": dataset["precipitation_probability"][1:],
            "precipitation": dataset["precipitation"][1:],
            "weather_code": dataset["weather_code"][1:],
            "wind_speed_10m": dataset["wind_speed_10m"][1:],
        },
    }


def _points_feature() -> dict[str, Any]:
    return {
        "type": "Feature",
        "properties": {
            "cwa": "TAE",
            "forecastZone": "FLZ017",
            "county": "FLC073",
            "timeZone": "America/New_York",
        },
    }


def _multi_alert_collection() -> dict[str, Any]:
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "id": "fixture-alert-1",
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[-84.4, 30.3], [-84.2, 30.3], [-84.2, 30.5], [-84.4, 30.3]]],
                },
                "properties": {
                    "event": "Flood Watch",
                    "severity": "Severe",
                    "urgency": "Future",
                    "certainty": "Possible",
                    "headline": "Fixture Flood Watch",
                    "description": "Fixture description with preserved wording.",
                    "instruction": "Fixture safety instruction.",
                    "areaDesc": "Fixture County",
                    "status": "Actual",
                    "messageType": "Alert",
                    "sent": "2026-12-22T12:00:00-05:00",
                    "effective": "2026-12-22T12:00:00-05:00",
                    "onset": "2026-12-23T06:00:00-05:00",
                    "ends": "2026-12-24T06:00:00-05:00",
                    "expires": "2026-12-23T12:00:00-05:00",
                    "senderName": "NWS Fixture",
                    "web": "https://example.test/alerts/fixture-alert-1",
                    "@id": "urn:fixture:alert-1",
                },
            },
            {
                "type": "Feature",
                "properties": {
                    "id": "fixture-alert-2",
                    "event": "Tornado Warning",
                    "severity": "Extreme",
                    "urgency": "Immediate",
                    "certainty": "Observed",
                    "headline": "Fixture Tornado Warning",
                    "description": "Fixture warning description.",
                    "instruction": "Take shelter now.",
                    "areaDesc": "Fixture Warning County",
                    "status": "Actual",
                    "messageType": "Alert",
                    "sent": "2026-12-22T13:00:00-05:00",
                    "effective": "2026-12-22T13:00:00-05:00",
                    "onset": "2026-12-22T13:00:00-05:00",
                    "ends": "2026-12-22T15:30:00-05:00",
                    "expires": "2026-12-22T16:00:00-05:00",
                    "senderName": "NWS Fixture",
                    "web": "https://example.test/alerts/fixture-alert-2",
                    "@id": "urn:fixture:alert-2",
                },
            },
        ],
    }


def _oversize_json_body() -> bytes:
    payload: dict[str, Any] = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "id": "fixture-oversize",
                "properties": {"id": "fixture-oversize", "description": ""},
            }
        ],
    }
    base = json.dumps(payload).encode()
    filler = "x" * (CAP_BYTES + 1 - len(base))
    payload["features"][0]["properties"]["description"] = filler
    body = json.dumps(payload).encode()
    assert len(body) > CAP_BYTES
    return body


INVALID_POINT = {
    "type": "https://api.weather.gov/problems/InvalidPoint",
    "status": 404,
    "title": "Invalid Point",
    "detail": "Fixture point is not supported.",
}


class FixtureHandler(BaseHTTPRequestHandler):
    server: FixtureHTTP  # type: ignore[assignment]

    def log_message(self, format: str, *args: object) -> None:
        return

    def _send_bytes(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        with contextlib.suppress(BrokenPipeError, ConnectionResetError):
            self.wfile.write(body)

    def _send_json(
        self, status: int, payload: object, content_type: str = "application/json"
    ) -> None:
        self._send_bytes(status, json.dumps(payload).encode(), content_type)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        self.server.requests.append({"path": parsed.path, "query": query})
        path = parsed.path

        if path == "/v1/search":
            self._send_json(200, {"results": [FIXED_GEOCODING_RESULT]})
            return
        if path == "/v1/forecast":
            if query.get("timeformat") == ["unixtime"] and "forecast_hours" in query:
                self._send_json(200, _metric_payload())
            elif "forecast_days" in query and "timeformat" not in query:
                self._send_json(200, _legacy_payload())
            else:
                self._send_json(400, {"error": "unsupported fixture forecast parameters"})
            return

        parts = [part for part in path.split("/") if part]
        mode = parts[0] if parts else ""
        if mode not in {
            "nws",
            "nws-empty",
            "nws-unsupported",
            "nws-unavailable",
            "nws-oversize",
        }:
            self._send_json(404, {"error": "not found"})
            return

        if "points" in parts:
            if mode == "nws-unsupported":
                self._send_json(404, INVALID_POINT, content_type="application/problem+json")
                return
            if mode == "nws-unavailable":
                self._send_json(503, {"status": 503, "title": "Unavailable"})
                return
            self._send_json(200, _points_feature(), content_type="application/geo+json")
            return

        if path.endswith("/alerts/active"):
            if mode == "nws-oversize":
                self._send_bytes(200, _oversize_json_body(), "application/geo+json")
                return
            if mode == "nws-empty":
                self._send_json(
                    200,
                    {"type": "FeatureCollection", "features": []},
                    content_type="application/geo+json",
                )
                return
            self._send_json(200, _multi_alert_collection(), content_type="application/geo+json")
            return

        self._send_json(404, {"error": "not found"})


class FixtureHTTP(ThreadingHTTPServer):
    requests: list[dict[str, Any]]

    def __init__(self, address: tuple[str, int]):
        super().__init__(address, FixtureHandler)
        self.requests = []


class FixtureServer:
    def __init__(self) -> None:
        self.http = FixtureHTTP(("127.0.0.1", 0))
        self.port = self.http.server_address[1]
        self.thread = threading.Thread(target=self.http.serve_forever, daemon=True)

    @property
    def requests(self) -> list[dict[str, Any]]:
        return self.http.requests

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def __enter__(self) -> FixtureServer:
        self.thread.start()
        return self

    def __exit__(self, *args: object) -> None:
        self.http.shutdown()
        self.http.server_close()
        self.thread.join(timeout=5)
