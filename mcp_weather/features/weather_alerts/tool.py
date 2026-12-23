"""
Weather Alerts Tool Implementation

Provides the get_weather_alerts tool for authoritative NWS alerts through MCP.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from aiohttp import ClientSession
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from mcp_service_kit.utils import inject_docstring, load_instruction
from pydantic import ValidationError

from mcp_weather.features.weather_alerts.models import (
    WeatherAlertsRequest,
    WeatherAlertsResponse,
)
from mcp_weather.shared.correlation import correlation_log, request_context

if TYPE_CHECKING:
    from mcp_weather.weather_alerts_service import WeatherAlertsService

logger = logging.getLogger(__name__)


def register_tool(mcp: FastMCP, alerts_service: WeatherAlertsService) -> None:
    """Register the get_weather_alerts tool with the MCP server."""

    @mcp.tool()
    @inject_docstring(lambda: load_instruction("instructions.md", __file__))  # type: ignore[untyped-decorator]
    async def get_weather_alerts(location: str) -> WeatherAlertsResponse:
        try:
            request = WeatherAlertsRequest(location=location)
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
                    f"MCP tool called: get_weather_alerts(location='{request.location}')",
                )
                async with ClientSession() as session:
                    response = await alerts_service.get_weather_alerts(session, request.location)
                correlation_log(
                    logger,
                    logging.INFO,
                    f"MCP tool completed: get_weather_alerts('{request.location}')",
                )
                return response
            except ToolError:
                raise
            except Exception as exc:
                correlation_log(
                    logger,
                    logging.ERROR,
                    "MCP tool error in get_weather_alerts",
                    error_type=type(exc).__name__,
                )
                raise
