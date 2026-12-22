"""
Weather MCP Server Package

An MCP server providing weather data via the Open-Meteo API, built on
mcp-service-kit.

Features:
    - FastMCP integration for AI tool access
    - stdio and HTTP transports
    - Redis-cached geocoding
    - Free Open-Meteo API (no API key required)

Usage:
    mcp-weather --mode stdio
    mcp-weather --mode http --port 3000 --no-auth
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("mcp-weather")
except PackageNotFoundError:  # pragma: no cover - running from a source tree without install
    __version__ = "0.0.0"

__author__ = "Geovanny Fajardo"

from mcp_weather.config import AppConfig, WeatherAPIConfig  # noqa: E402
from mcp_weather.models import LocationData  # noqa: E402
from mcp_weather.server import WeatherMCPServer, WeatherMCPService, main  # noqa: E402
from mcp_weather.weather_service import WeatherService  # noqa: E402

__all__ = [
    # Server
    "main",
    "WeatherMCPService",
    "WeatherMCPServer",
    # Configuration
    "AppConfig",
    "WeatherAPIConfig",
    # Core services
    "WeatherService",
    "LocationData",
    # Metadata
    "__version__",
    "__author__",
]
