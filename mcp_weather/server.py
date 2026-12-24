"""
Weather MCP server implementation using mcp-service-kit

Uses a feature-based architecture where each feature has its own
models and tool implementation.

Run it with:
    mcp-weather --mode stdio
    mcp-weather --mode http --port 3000 --no-auth
"""

import logging

from fastmcp import FastMCP
from fastmcp.server.middleware import Middleware
from key_value.aio.protocols import AsyncKeyValue
from key_value.aio.stores.memory import MemoryStore
from key_value.aio.stores.null import NullStore
from mcp_service_kit import BaseMCPServer, BaseService, create_main_with_modes

from mcp_weather import __version__
from mcp_weather.config import AppConfig
from mcp_weather.features import daily_weather, geocoding, hourly_weather, weather_alerts
from mcp_weather.geocoding_service import GeocodingService
from mcp_weather.shared.correlation import RequestCorrelationMiddleware
from mcp_weather.weather_alerts_service import WeatherAlertsService
from mcp_weather.weather_service import WeatherService

logger = logging.getLogger(__name__)


# ============================================================================
# Weather Service Implementation
# ============================================================================


class WeatherMCPService(BaseService):
    """
    Weather service implementation for MCP

    This service provides weather forecast functionality via
    Open-Meteo API with cached geocoding (in memory by default, or Redis).
    """

    def __init__(self, config: AppConfig):
        """
        Initialize the weather service

        Args:
            config: Application configuration
        """
        self.config = config
        self.weather_service: WeatherService | None = None
        self.geocoding_service: GeocodingService | None = None
        self.alerts_service: WeatherAlertsService | None = None

    def initialize(self) -> None:
        """Initialize the weather service and its dependencies"""
        cache = self._create_cache()

        self.geocoding_service = GeocodingService(self.config.weather_api.geocoding_url, cache)
        self.weather_service = WeatherService(self.config.weather_api, cache)
        self.alerts_service = WeatherAlertsService(self.config.weather_api, self.geocoding_service)

        logger.info(
            f"WeatherMCPService initialized with {self.config.cache.backend} geocoding cache"
        )

    def _create_cache(self) -> AsyncKeyValue:
        """Create the geocoding cache for the configured backend"""
        backend = self.config.cache.backend

        if backend == "redis":
            try:
                from mcp_service_kit.cache import create_redis_store
            except ImportError as e:
                raise ValueError(
                    "WEATHER_CACHE_BACKEND=redis needs the redis extra: "
                    "pip install 'mcp-weather[redis]'"
                ) from e
            # Falls back to no caching if Redis is down
            return create_redis_store(self.config.redis_cache)

        if backend == "none":
            return NullStore()

        return MemoryStore(
            default_collection=self.config.redis_cache.namespace,
            max_entries_per_collection=self.config.cache.max_entries,
        )

    def get_service_name(self) -> str:
        """Get the name of this service"""
        return "mcp-weather"

    def register_mcp_tools(self, mcp: FastMCP) -> None:
        """Register MCP tools for the weather service"""
        if (
            self.weather_service is None
            or self.geocoding_service is None
            or self.alerts_service is None
        ):
            raise ValueError("Weather service not initialized")

        # Register tools from feature modules
        hourly_weather.tool.register_tool(mcp, self.weather_service)
        daily_weather.tool.register_tool(mcp, self.weather_service)
        weather_alerts.tool.register_tool(mcp, self.alerts_service)
        geocoding.tool.register_tool(mcp, self.geocoding_service)

        logger.info(
            "Registered hourly weather, daily weather, weather alerts, and geocoding tools "
            "with MCP server"
        )


# ============================================================================
# Weather MCP Server Implementation
# ============================================================================


class WeatherMCPServer(BaseMCPServer):
    """
    Weather-specific MCP server implementation

    HTTP transport is served without authentication; protect it at the
    gateway or network level.
    """

    def create_middleware(self) -> list[Middleware]:
        """Install request correlation middleware for every tool call."""
        return [RequestCorrelationMiddleware()]

    @property
    def service_title(self) -> str:
        """Get the title for this MCP service"""
        return "Weather MCP Server"

    @property
    def service_description(self) -> str:
        """Get the description for this MCP service"""
        return (
            "MCP server for weather forecasts, geocoding, and authoritative US National "
            "Weather Service alerts; use get_weather_alerts for warnings, severe-weather or "
            "safety questions, and briefings that make alert claims."
        )

    @property
    def service_version(self) -> str:
        """Get the version string for this MCP service"""
        return __version__

    @property
    def instructions(self) -> str:
        """Guidance sent to MCP clients on connect"""
        return (
            "Use get_hourly_weather for current conditions and upcoming hourly forecast, "
            "get_daily_weather for multi-day outlooks, get_weather_alerts for official US NWS "
            "warnings, watches, advisories, severe-weather or safety questions, and any briefing "
            "that makes alert claims, and geocode_location to resolve a place name to coordinates "
            "and timezone. "
            "Forecasts contain no alert data and must never justify 'no alerts'. Alert status "
            "is success (alerts list, possibly empty), unavailable (could not check), or "
            "unsupported (no NWS support); only success with an empty alerts list supports "
            "saying no active alerts were reported. Locations work best as 'City, Country' or "
            "'City, State, USA'."
        )


# ============================================================================
# Main Entry Point
# ============================================================================

main = create_main_with_modes(
    WeatherMCPServer,
    WeatherMCPService,
    AppConfig,
    "mcp-weather",
    "Weather MCP Server - Provides weather data via MCP protocol",
)


__all__ = ["main", "WeatherMCPService", "WeatherMCPServer"]


if __name__ == "__main__":
    main()
