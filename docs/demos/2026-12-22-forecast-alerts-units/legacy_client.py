"""Run the frozen v0.4.0 hourly tool against the local fixture server."""

from __future__ import annotations

import asyncio
import json
import os
import socket
import sys
from typing import Any

from fastmcp import Client

import mcp_weather
from mcp_weather.config import AppConfig
from mcp_weather.server import WeatherMCPServer, WeatherMCPService

_ORIG_GETADDRINFO = socket.getaddrinfo


def _loopback_only(host: object, *args: Any, **kwargs: Any) -> Any:
    if host not in ("127.0.0.1", "localhost", None, "", b"127.0.0.1"):
        raise OSError(f"blocked non-loopback host in fixture check: {host!r}")
    return _ORIG_GETADDRINFO(host, *args, **kwargs)


async def run(port: int) -> dict[str, object]:
    assert mcp_weather.__version__ == "0.4.0", mcp_weather.__version__
    base = f"http://127.0.0.1:{port}"
    os.environ["WEATHER_API_URL"] = f"{base}/v1/forecast"
    os.environ["WEATHER_GEOCODING_URL"] = f"{base}/v1/search"
    os.environ["WEATHER_CACHE_BACKEND"] = "none"
    config = AppConfig()
    service = WeatherMCPService(config)
    service.initialize()
    app = WeatherMCPServer(config.server, service).create_mcp_app()
    socket.getaddrinfo = _loopback_only
    async with Client(app) as client:
        result = await client.call_tool(
            "get_hourly_weather", {"location": "Tallahassee, FL, USA"}, raise_on_error=False
        )
    assert result.is_error is False, result.structured_content
    data = result.structured_content
    assert data is not None
    raw = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    hours = data["hourly_forecast"]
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


def main() -> None:
    print(json.dumps(asyncio.run(run(int(sys.argv[1])))))


if __name__ == "__main__":
    main()
