"""Live HTTP smoke summary for the four-tool contract."""

from __future__ import annotations

import argparse
import asyncio
import json
from typing import Any

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport


async def call_data(client: Client, name: str, arguments: dict[str, Any], timeout: float = 30.0):
    result = await asyncio.wait_for(
        client.call_tool(name, arguments, raise_on_error=False), timeout=timeout
    )
    if result.is_error:
        raise RuntimeError(f"{name}: {result.structured_content}")
    data = result.structured_content
    if not isinstance(data, dict):
        raise RuntimeError(f"{name}: missing structured content")
    return data


def alert_summary(data: dict[str, Any]) -> dict[str, Any]:
    alerts = data["alerts"]
    return {
        "status": data["status"],
        "alerts_count": None if alerts is None else len(alerts),
        "coverage": data["coverage"],
        "timezone": data["timezone"],
        "provider": data["provider"],
        "retrieved_at": data["retrieved_at"],
        "request_id": data["request_id"],
        "alerts": []
        if alerts is None
        else [
            {
                "id": alert["id"],
                "event": alert["event"],
                "severity": alert["severity"],
                "urgency": alert["urgency"],
                "onset": alert["onset"],
                "ends": alert["ends"],
                "expires": alert["expires"],
            }
            for alert in alerts[:5]
        ],
    }


async def run(url: str) -> dict[str, Any]:
    summary: dict[str, Any] = {}
    transport = StreamableHttpTransport(url=url)
    async with Client(transport=transport) as client:
        tools = sorted(tool.name for tool in await client.list_tools())

        hourly = await call_data(client, "get_hourly_weather", {"location": "Tallahassee, FL, USA"})
        first_hour = hourly["hourly_forecast"][0]
        current = hourly["current_conditions"]
        assert len(hourly["hourly_forecast"]) == 12
        assert hourly["requested_hours"] == 12
        assert hourly["unit_system"] == "metric"
        assert hourly["retrieved_at"].endswith("Z")
        assert hourly["request_id"]
        assert "current_source" in hourly and "forecast_source" in hourly
        summary["hourly_metric"] = {
            "location": hourly["location"],
            "country": hourly["country"],
            "timezone": hourly["timezone"],
            "unit_system": hourly["unit_system"],
            "requested_hours": hourly["requested_hours"],
            "count": len(hourly["hourly_forecast"]),
            "first_time": first_hour["time"],
            "last_time": hourly["hourly_forecast"][-1]["time"],
            "current_time": current["time"],
            "current_age_seconds": hourly["current_age_seconds"],
            "current_weather": current["weather"],
            "current_weather_code": current["weather_code"],
            "current_keys": sorted(current),
            "hourly_keys": sorted(first_hour),
            "retrieved_at": hourly["retrieved_at"],
            "current_source": hourly["current_source"],
            "forecast_source": hourly["forecast_source"],
            "data_source": hourly["data_source"],
            "request_id": hourly["request_id"],
        }

        hourly_auto = await call_data(
            client,
            "get_hourly_weather",
            {"location": "Tallahassee, FL, USA", "units": "auto"},
        )
        assert hourly_auto["unit_system"] == "imperial"
        assert hourly_auto["current_conditions"]["temperature"]["unit"] == "°F"
        assert hourly_auto["current_conditions"]["wind"]["unit"] == "mph"
        summary["hourly_auto_us"] = {
            "unit_system": hourly_auto["unit_system"],
            "temperature_unit": hourly_auto["current_conditions"]["temperature"]["unit"],
            "wind_unit": hourly_auto["current_conditions"]["wind"]["unit"],
            "request_id": hourly_auto["request_id"],
        }

        paris_auto = await call_data(
            client,
            "get_hourly_weather",
            {"location": "Paris, France", "units": "auto"},
        )
        assert paris_auto["unit_system"] == "metric"
        assert paris_auto["current_conditions"]["temperature"]["unit"] == "°C"
        summary["hourly_auto_france"] = {
            "unit_system": paris_auto["unit_system"],
            "temperature_unit": paris_auto["current_conditions"]["temperature"]["unit"],
            "request_id": paris_auto["request_id"],
        }

        daily = await call_data(
            client,
            "get_daily_weather",
            {"location": "Tallahassee, FL, USA", "days": 3, "units": "auto"},
        )
        assert daily["unit_system"] == "imperial"
        assert daily["requested_days"] == 3
        assert len(daily["daily_forecast"]) == 3
        assert "current_source" not in daily
        assert daily["retrieved_at"].endswith("Z")
        assert daily["request_id"]
        summary["daily_auto_us"] = {
            "location": daily["location"],
            "timezone": daily["timezone"],
            "unit_system": daily["unit_system"],
            "requested_days": daily["requested_days"],
            "count": len(daily["daily_forecast"]),
            "dates": [day["date"] for day in daily["daily_forecast"]],
            "first": daily["daily_forecast"][0],
            "forecast_source": daily["forecast_source"],
            "data_source": daily["data_source"],
            "retrieved_at": daily["retrieved_at"],
            "request_id": daily["request_id"],
        }

        geocode = await call_data(client, "geocode_location", {"location": "Tallahassee, FL, USA"})
        assert geocode["request_id"]
        summary["geocode"] = {
            "location": geocode["location"],
            "country": geocode["country"],
            "timezone": geocode["timezone"],
            "coordinates": geocode["coordinates"],
            "request_id": geocode["request_id"],
        }

        summary["tools"] = tools
        summary["alerts"] = {}
        for label, location in [
            ("tallahassee", "Tallahassee, FL, USA"),
            ("paris", "Paris, France"),
            ("honolulu", "Honolulu, HI, USA"),
            ("boise", "Boise, ID, USA"),
        ]:
            alerts = await call_data(
                client, "get_weather_alerts", {"location": location}, timeout=50.0
            )
            summary["alerts"][label] = alert_summary(alerts)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:3997/mcp")
    args = parser.parse_args()
    print(json.dumps(asyncio.run(run(args.url)), indent=2))


if __name__ == "__main__":
    main()
