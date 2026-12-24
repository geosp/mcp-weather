#!/usr/bin/env python3
"""
Test script for the Weather MCP Server over HTTP.

Exercises the four tools: get_hourly_weather, get_daily_weather, get_weather_alerts,
and geocode_location in eager or dynamic discovery mode. Typed alert statuses
(success/unavailable/unsupported) are reported without treating unavailable/unsupported
as a crash. Client wait times cover the server's combined provider budgets.

Requirements:
    - Server running with HTTP transport: uv run mcp-weather --mode http --no-auth
    - Optional: a Bearer token, when testing through a gateway that requires one

Usage:
    ./test-mcp.sh [LOCATION]
    MCP_TOKEN="your-token" ./test-mcp.sh "Vancouver, Canada"
    uv run python tools/test_weather_mcp_client.py --url http://localhost:3000/mcp "Paris, France"
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from typing import Any

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport

EXPECTED_TOOLS = (
    "get_hourly_weather",
    "get_daily_weather",
    "get_weather_alerts",
    "geocode_location",
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Test Weather MCP Server")
    parser.add_argument("location", nargs="?", help="Location to test")
    parser.add_argument(
        "--url",
        default=os.getenv("MCP_URL", "http://localhost:3000/mcp"),
        help="MCP endpoint URL (default: $MCP_URL or http://localhost:3000/mcp)",
    )
    parser.add_argument(
        "--token",
        default=os.getenv("MCP_TOKEN"),
        help="Optional Bearer token (default: $MCP_TOKEN)",
    )
    return parser


def extract_structured_content(result: Any) -> tuple[dict[str, Any] | None, str | None]:
    if result.is_error:
        error = (result.structured_content or {}).get("error", {})
        return (
            None,
            f"Tool error [{error.get('code', 'unknown')}]: {error.get('message', 'unknown error')}",
        )
    data = result.structured_content
    if not data:
        return None, "No structured data returned"
    return data, None


def measurement_text(measurement: dict[str, Any]) -> str:
    value = measurement.get("value")
    unit = measurement.get("unit", "")
    if value is None:
        return f"n/a {unit}".strip()
    return f"{value} {unit}".strip()


async def call_tool_data(
    client: Client,
    name: str,
    arguments: dict[str, Any],
    timeout: float = 65.0,
    *,
    dynamic: bool = False,
) -> tuple[dict[str, Any] | None, str | None]:
    if dynamic:
        request = client.call_tool(
            "call_tool", {"name": name, "arguments": arguments}, raise_on_error=False
        )
    else:
        request = client.call_tool(name, arguments, raise_on_error=False)
    result = await asyncio.wait_for(request, timeout=timeout)
    return extract_structured_content(result)


async def run_weather_mcp_test(
    url: str, location: str | None = None, auth_token: str | None = None
) -> bool:
    """Test the Weather MCP Server over HTTP."""
    if not location:
        location = "Tallahassee, FL, USA"

    print("Testing Weather MCP Server")
    print("=" * 70)
    print(f"Token: {auth_token[:20] + '...' if auth_token else 'none'}")
    print(f"URL: {url}")
    print()

    try:
        headers = {"Authorization": f"Bearer {auth_token}"} if auth_token else None
        transport = StreamableHttpTransport(url=url, headers=headers)

        async with Client(transport=transport) as client:
            print("Connected successfully")

            print("\n" + "=" * 70)
            print("Available Tools")
            print("-" * 70)
            tools = await asyncio.wait_for(client.list_tools(), timeout=10.0)
            names = {tool.name for tool in tools}
            for tool in tools:
                print(f"- {tool.name}")
                if hasattr(tool, "description") and tool.description:
                    desc = tool.description.split("\n")[0]
                    print(f"  {desc[:100]}")
            dynamic = "call_tool" in names and all(name not in names for name in EXPECTED_TOOLS)
            if dynamic:
                print("\nDiscovery mode: dynamic (call_tool)")
            else:
                missing = [name for name in EXPECTED_TOOLS if name not in names]
                if missing:
                    print(f"\nMissing expected tools: {', '.join(missing)}")
                    return False

            print("\n" + "=" * 70)
            print("Hourly Weather")
            print("-" * 70)
            print(f"Location: {location}")
            hourly, error_message = await call_tool_data(
                client, "get_hourly_weather", {"location": location}, timeout=65.0, dynamic=dynamic
            )
            if error_message is not None:
                print(error_message)
                return False
            assert hourly is not None
            current = hourly["current_conditions"]
            print(f"Resolved: {hourly['location']}, {hourly.get('country', '')}")
            print(f"Unit system: {hourly['unit_system']} | Timezone: {hourly['timezone']}")
            print(f"Conditions: {current['weather'] or 'unknown'}")
            print(f"Temperature: {measurement_text(current['temperature'])}")
            print(f"Feels like: {measurement_text(current['feels_like'])}")
            print(f"Humidity: {measurement_text(current['humidity'])}")
            wind = current["wind"]
            print(f"Wind: {wind['speed']} {wind['unit']} {wind['direction'] or 'n/a'}")
            print("Next 3 hours:")
            for hour in hourly["hourly_forecast"][:3]:
                print(
                    f"  {hour['time']}: {measurement_text(hour['temperature'])}, "
                    f"{hour['weather'] or 'unknown'}"
                )
            print(f"request_id: {hourly['request_id']}")

            print("\n" + "=" * 70)
            print("Daily Weather")
            print("-" * 70)
            daily, error_message = await call_tool_data(
                client,
                "get_daily_weather",
                {"location": location, "days": 3},
                timeout=65.0,
                dynamic=dynamic,
            )
            if error_message is not None:
                print(error_message)
                return False
            assert daily is not None
            print(
                f"Unit system: {daily['unit_system']} | Requested days: {daily['requested_days']}"
            )
            print(f"request_id: {daily['request_id']}")
            for day in daily["daily_forecast"]:
                print(
                    f"  {day['date']}: max {measurement_text(day['temperature_max'])}, "
                    f"min {measurement_text(day['temperature_min'])}, "
                    f"precip max {measurement_text(day['precipitation_probability_max'])}, "
                    f"{day['weather'] or 'unknown'}"
                )

            print("\n" + "=" * 70)
            print("Weather Alerts (US NWS)")
            print("-" * 70)
            alerts_data, error_message = await call_tool_data(
                client,
                "get_weather_alerts",
                {"location": location},
                timeout=50.0,
                dynamic=dynamic,
            )
            if error_message is not None:
                print(error_message)
                return False
            assert alerts_data is not None
            status = alerts_data["status"]
            coverage = alerts_data["coverage"]
            print(f"Status: {status} | Provider: {alerts_data['provider']}")
            print(f"Coverage supported: {coverage['supported']} | Office: {coverage['office']}")
            print(f"Timezone: {alerts_data['timezone']} | request_id: {alerts_data['request_id']}")
            if status == "success":
                active = alerts_data["alerts"] or []
                print(f"Active alerts: {len(active)}")
                for alert in active[:3]:
                    print(
                        f"  {alert['severity'] or 'unknown'} / {alert['urgency'] or 'unknown'}: "
                        f"{alert['event'] or 'unknown'} | onset={alert['onset']} "
                        f"ends={alert['ends']} expires={alert['expires']}"
                    )
                if not active:
                    print("No active alerts reported by NWS as of retrieved_at.")
            elif status == "unavailable":
                print("Alerts could not be checked; do not treat this as no active alerts.")
            else:
                print("NWS does not support this location; do not treat this as no active alerts.")

            print("\n" + "=" * 70)
            print("Geocode Location")
            print("-" * 70)
            geocode, error_message = await call_tool_data(
                client,
                "geocode_location",
                {"location": location},
                timeout=35.0,
                dynamic=dynamic,
            )
            if error_message is not None:
                print(error_message)
                return False
            assert geocode is not None
            coordinates = geocode["coordinates"]
            print(
                f"{geocode['location']}, {geocode.get('country', '')} | "
                f"{geocode['timezone']} | {coordinates['latitude']}, {coordinates['longitude']}"
            )
            print(f"request_id: {geocode['request_id']}")

            print("\nAll tests passed!")
            return True

    except TimeoutError:
        print("\nTimeout - server not responding")
        return False
    except Exception as e:
        print(f"\nError: {e}")
        import traceback

        traceback.print_exc()
        return False


def main() -> int:
    args = build_parser().parse_args()
    success = asyncio.run(run_weather_mcp_test(args.url, args.location, args.token))
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
