"""
Hourly Weather Tool Implementation

Provides the get_hourly_weather tool for accessing weather forecasts
through the MCP protocol.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Annotated, Literal

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from mcp_service_kit.utils import inject_docstring, load_instruction
from pydantic import Field, StrictInt, ValidationError

from mcp_weather.features.hourly_weather.models import HourlyWeatherRequest, WeatherResponse
from mcp_weather.shared.correlation import correlation_log, request_context

if TYPE_CHECKING:
    from mcp_weather.weather_service import WeatherService

logger = logging.getLogger(__name__)


def register_tool(mcp: FastMCP, weather_service: WeatherService) -> None:
    """Register the get_hourly_weather tool with the MCP server."""

    @mcp.tool()
    @inject_docstring(lambda: load_instruction("instructions.md", __file__))  # type: ignore[untyped-decorator]
    async def get_hourly_weather(
        location: str,
        hours: Annotated[StrictInt, Field(ge=1, le=48)] = 12,
        units: Literal["metric", "imperial", "auto"] = "metric",
    ) -> WeatherResponse:
        try:
            request = HourlyWeatherRequest(location=location, hours=hours, units=units)
        except ValidationError as exc:
            correlation_log(
                logger,
                logging.WARNING,
                "MCP tool validation error",
                error_type=type(exc).__name__,
            )
            raise ToolError("Invalid location") from None

        with request_context():
            try:
                correlation_log(
                    logger,
                    logging.INFO,
                    f"MCP tool called: get_hourly_weather(location='{request.location}')",
                )
                weather_response = await weather_service.get_weather(
                    request.location, hours=request.hours, units=request.units
                )
                correlation_log(
                    logger,
                    logging.INFO,
                    f"MCP tool completed: get_hourly_weather('{request.location}')",
                )
                return weather_response
            except ToolError:
                raise
            except Exception as exc:
                correlation_log(
                    logger,
                    logging.ERROR,
                    "MCP tool error in get_hourly_weather",
                    error_type=type(exc).__name__,
                )
                raise
