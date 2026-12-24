"""
Geocoding Tool Implementation

Provides the geocode_location tool for converting locations into
coordinates through the MCP protocol.
"""

import logging

from aiohttp import ClientSession
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from mcp_service_kit.utils import inject_docstring, load_instruction
from pydantic import ValidationError

from mcp_weather.features.geocoding.models import GeocodingRequest, GeocodingResponse
from mcp_weather.geocoding_service import GeocodingService
from mcp_weather.shared.correlation import correlation_log, request_context
from mcp_weather.shared.models import Coordinates

logger = logging.getLogger(__name__)


def register_tool(mcp: FastMCP, geocoding_service: GeocodingService) -> None:
    """Register the geocode tool with the MCP server."""

    @mcp.tool()
    @inject_docstring(lambda: load_instruction("instructions.md", __file__))  # type: ignore[untyped-decorator]
    async def geocode_location(location: str) -> GeocodingResponse:
        try:
            request = GeocodingRequest(location=location)
        except ValidationError as exc:
            correlation_log(
                logger,
                logging.WARNING,
                "MCP tool validation error",
                error_type=type(exc).__name__,
            )
            raise ToolError("Invalid location") from None

        with request_context() as request_id:
            try:
                correlation_log(
                    logger,
                    logging.INFO,
                    f"Processing geocoding request for: {request.location}",
                )
                async with ClientSession() as session:
                    location_data = await geocoding_service.get_location_coordinates(
                        session, request.location
                    )
                response = GeocodingResponse(
                    location=location_data.name,
                    country=location_data.country,
                    coordinates=Coordinates(
                        latitude=location_data.latitude,
                        longitude=location_data.longitude,
                    ),
                    timezone=location_data.timezone,
                    request_id=request_id,
                )
                correlation_log(
                    logger,
                    logging.INFO,
                    f"Geocoded {request.location} to {location_data.name}, {location_data.country}",
                )
                return response
            except ToolError:
                raise
            except Exception as exc:
                correlation_log(
                    logger,
                    logging.ERROR,
                    "MCP tool error in geocode_location",
                    error_type=type(exc).__name__,
                )
                raise
