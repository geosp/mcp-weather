#!/usr/bin/env python3
"""
Test script for the Weather MCP Server over HTTP.

Tests MCP protocol connection and weather tool functionality.

Requirements:
    - Server running with HTTP transport: uv run mcp-weather --mode http --no-auth
    - Optional: a Bearer token, when testing through a gateway that requires one

Usage:
    ./test-mcp.sh [LOCATION]
    MCP_TOKEN="your-token" ./test-mcp.sh "Vancouver, Canada"
    uv run python tools/test_weather_mcp_client.py --url http://localhost:3000/mcp "Paris, France"
"""

import argparse
import asyncio
import os
import sys

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport


async def run_weather_mcp_test(
    url: str, location: str | None = None, auth_token: str | None = None
) -> bool:
    """
    Test the Weather MCP Server

    Args:
        url: MCP endpoint URL
        location: Optional location to test (default: "Tallahassee, FL, USA")
        auth_token: Optional Bearer token
    """

    if not location:
        location = "Tallahassee, FL, USA"

    print("🧪 Testing Weather MCP Server")
    print("=" * 70)
    print(f"🔐 Token: {auth_token[:20] + '...' if auth_token else 'none'}")
    print(f"🔗 URL: {url}")
    print()

    try:
        headers = {"Authorization": f"Bearer {auth_token}"} if auth_token else None
        transport = StreamableHttpTransport(url=url, headers=headers)

        async with Client(transport=transport) as client:
            print("✅ Connected successfully")

            # Test 1: List Tools
            print("\n" + "=" * 70)
            print("📋 Available Tools")
            print("-" * 70)

            tools = await asyncio.wait_for(client.list_tools(), timeout=10.0)

            for tool in tools:
                print(f"🔧 {tool.name}")
                if hasattr(tool, "description") and tool.description:
                    desc = tool.description.split("\n")[0]
                    print(f"   {desc[:100]}")

            # Test 2: Call Weather Tool
            print("\n" + "=" * 70)
            print("🌤️  Testing Weather Tool")
            print("-" * 70)

            print(f"📍 Location: {location}")

            result = await asyncio.wait_for(
                client.call_tool(
                    "get_hourly_weather", {"location": location}, raise_on_error=False
                ),
                timeout=15.0,
            )

            if result.is_error:
                error = (result.structured_content or {}).get("error", {})
                print(
                    f"❌ Tool error [{error.get('code', 'unknown')}]: "
                    f"{error.get('message', 'unknown error')}"
                )
                return False

            weather_data = result.structured_content
            if not weather_data:
                print("❌ No structured weather data returned")
                return False

            location = weather_data["location"]
            country = weather_data.get("country", "")
            current = weather_data["current_conditions"]

            print("\n📊 Current Weather")
            print(f"{'─' * 70}")
            print(f"📍 {location}, {country}")
            temp = current["temperature"]["value"]
            feels_like = current["feels_like"]["value"]
            print(f"🌡️  {temp}°C (feels like {feels_like}°C)")
            print(f"☁️  {current['weather']}")
            print(f"💧 Humidity: {current['humidity']['value']}%")
            print(f"💨 Wind: {current['wind']['speed']} km/h {current['wind']['direction']}")

            # Forecast
            forecast = weather_data["hourly_forecast"][:3]
            print("\n📅 Next 3 Hours")
            print(f"{'─' * 70}")
            for hour in forecast:
                print(f"{hour['time']}: {hour['temperature']['value']}°C, {hour['weather']}")

            print("\n✅ All tests passed!")
            return True

    except TimeoutError:
        print("\n❌ Timeout - server not responding")
        return False
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    # Parse command line arguments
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
    args = parser.parse_args()

    # Run the test
    success = asyncio.run(run_weather_mcp_test(args.url, args.location, args.token))
    sys.exit(0 if success else 1)
