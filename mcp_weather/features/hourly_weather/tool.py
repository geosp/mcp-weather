"""
Hourly Weather Tool Implementation

Provides the get_hourly_weather tool for accessing weather forecasts
through the MCP protocol.
"""

import logging

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from mcp_service_kit.utils import inject_docstring, load_instruction
from pydantic import ValidationError

from mcp_weather.features.hourly_weather.models import WeatherRequest, WeatherResponse
from mcp_weather.weather_service import WeatherService

logger = logging.getLogger(__name__)


def register_tool(mcp: FastMCP, weather_service: WeatherService) -> None:
    """
    Register the get_hourly_weather tool with the MCP server

    Args:
        mcp: FastMCP server instance
        weather_service: WeatherService instance for fetching data
    """

    @mcp.tool()
    @inject_docstring(lambda: load_instruction("instructions.md", __file__))  # type: ignore[untyped-decorator]
    async def get_hourly_weather(location: str) -> WeatherResponse:
        try:
            logger.info(f"MCP tool called: get_hourly_weather(location='{location}')")

            request = WeatherRequest(location=location)
            weather_response = await weather_service.get_weather(request.location)

            logger.info(
                f"MCP tool completed: get_hourly_weather('{location}') -> "
                f"{weather_response.current_conditions.temperature.value}°C"
            )

            return weather_response

        except ValidationError as e:
            logger.warning(f"MCP tool validation error: {e}")
            raise ToolError("Invalid location") from None
        except ToolError:
            raise
        except Exception as e:
            logger.error(f"MCP tool error in get_hourly_weather('{location}'): {e}")
            raise
