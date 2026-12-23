"""Run the frozen v0.4.0 hourly tool against the local fixture server."""

from __future__ import annotations

import asyncio
import json
import os
import sys

from fastmcp import Client

from mcp_weather.config import AppConfig
from mcp_weather.server import WeatherMCPServer, WeatherMCPService


async def run(port: int) -> dict[str, object]:
    base = f"http://127.0.0.1:{port}"
    os.environ["WEATHER_API_URL"] = f"{base}/v1/forecast"
    os.environ["WEATHER_GEOCODING_URL"] = f"{base}/v1/search"
    config = AppConfig()
    service = WeatherMCPService(config)
    service.initialize()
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
    return {
        "bytes": len(raw),
        "count": len(hours),
        "location": data["location"],
        "first_time": hours[0]["time"],
        "last_time": hours[-1]["time"],
    }


def main() -> None:
    print(json.dumps(asyncio.run(run(int(sys.argv[1])))))


if __name__ == "__main__":
    main()
