"""
Configuration management for Weather MCP Server

Combines the mcp-service-kit configuration classes with the weather-specific
settings. Each section reads its own environment variables when instantiated.
"""

from importlib.metadata import PackageNotFoundError, version
from typing import Literal

from mcp_service_kit import BaseServerConfig, RedisCacheConfig
from pydantic import AliasChoices, BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_nws_user_agent() -> str:
    """Build the default NWS User-Agent from the installed package version."""
    try:
        package_version = version("mcp-weather")
    except PackageNotFoundError:
        package_version = "0.0.0"
    return f"mcp-weather/{package_version} (https://github.com/geosp/mcp-weather)"


class CacheConfig(BaseSettings):
    """
    Geocoding cache configuration

    Environment variables: WEATHER_CACHE_BACKEND, WEATHER_CACHE_MAX_ENTRIES
    """

    model_config = SettingsConfigDict(env_prefix="WEATHER_CACHE_", extra="ignore")

    backend: Literal["memory", "redis", "none"] = Field(
        default="memory",
        description=(
            "'memory' (in-process), 'redis' (needs the [redis] extra and MCP_REDIS_*), or 'none'"
        ),
    )
    max_entries: int = Field(
        default=1000, ge=1, description="Maximum locations kept by the memory backend"
    )


class WeatherAPIConfig(BaseSettings):
    """
    Weather provider configuration

    URLs for geocoding, weather, and NWS alert endpoints, plus the NWS User-Agent.
    No API key is required. Environment variables: WEATHER_GEOCODING_URL,
    WEATHER_API_URL, WEATHER_NWS_ALERTS_URL, WEATHER_NWS_POINTS_URL,
    WEATHER_NWS_USER_AGENT
    """

    model_config = SettingsConfigDict(env_prefix="WEATHER_", extra="ignore")

    geocoding_url: str = Field(
        default="https://geocoding-api.open-meteo.com/v1/search",
        description="Open-Meteo Geocoding API endpoint",
    )
    weather_url: str = Field(
        default="https://api.open-meteo.com/v1/forecast",
        validation_alias=AliasChoices("WEATHER_API_URL", "weather_url"),
        description="Open-Meteo Weather API endpoint",
    )
    nws_alerts_url: str = Field(
        default="https://api.weather.gov/alerts/active",
        description="NWS active alerts endpoint",
    )
    nws_points_url: str = Field(
        default="https://api.weather.gov/points",
        description="NWS point metadata endpoint",
    )
    nws_user_agent: str = Field(
        default_factory=_default_nws_user_agent,
        description="User-Agent header required for NWS API requests",
    )


def _default_redis_config() -> RedisCacheConfig:
    """Redis config from MCP_REDIS_*, with keys under 'weather' unless MCP_REDIS_NAMESPACE is set"""
    config = RedisCacheConfig()
    if "namespace" not in config.model_fields_set:
        config.namespace = "weather"
    return config


class WeatherServerConfig(BaseServerConfig):
    """Server configuration with eager tool discovery as the default."""

    tool_discovery: Literal["dynamic", "eager"] = Field(
        default="eager",
        description=(
            "How the tool catalog is advertised: 'eager' lists every tool directly, "
            "'dynamic' shows only the search and dispatch tools"
        ),
    )


class AppConfig(BaseModel):
    """
    Complete application configuration

    Aggregates all configuration sections into a single object. The server
    section is passed to the server; the rest go to the service.
    """

    server: WeatherServerConfig = Field(default_factory=WeatherServerConfig)
    cache: CacheConfig = Field(default_factory=CacheConfig)
    redis_cache: RedisCacheConfig = Field(default_factory=_default_redis_config)
    weather_api: WeatherAPIConfig = Field(default_factory=WeatherAPIConfig)
