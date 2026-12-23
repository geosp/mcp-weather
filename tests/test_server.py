import asyncio
import logging
import os

import pytest
from fastmcp import Client
from mcp_service_kit.server import apply_cli_args_to_environment, create_standard_cli_parser

from mcp_weather.config import AppConfig, WeatherServerConfig
from mcp_weather.server import WeatherMCPServer, WeatherMCPService


@pytest.fixture(autouse=True)
def isolate_environment(monkeypatch):
    monkeypatch.setattr(os, "environ", os.environ.copy())
    monkeypatch.delenv("MCP_TRANSPORT", raising=False)
    monkeypatch.delenv("MCP_AUTH_ENABLED", raising=False)
    monkeypatch.delenv("MCP_TOOL_DISCOVERY", raising=False)
    monkeypatch.delenv("MCP_PORT", raising=False)
    monkeypatch.delenv("MCP_HOST", raising=False)
    monkeypatch.delenv("WEATHER_CACHE_BACKEND", raising=False)


def make_server(config: AppConfig) -> WeatherMCPServer:
    service = WeatherMCPService(config)
    service.initialize()
    return WeatherMCPServer(config.server, service)


def test_http_startup_refuses_auth_enabled_without_provider() -> None:
    config = AppConfig().model_copy(
        update={"server": WeatherServerConfig(transport="http", auth_enabled=True)}
    )

    with pytest.raises(ValueError, match="auth enabled"):
        make_server(config).create_mcp_app()


def test_http_startup_accepts_no_auth_flag(caplog) -> None:
    parser = create_standard_cli_parser("Test Weather MCP Server")
    args = parser.parse_args(["--mode", "http", "--no-auth"])
    apply_cli_args_to_environment(args)
    config = AppConfig()
    caplog.set_level(logging.WARNING, logger="mcp_service_kit.server")
    server = make_server(config)

    server.create_mcp_app()

    assert config.server.auth_enabled is False
    assert server.http_endpoint_url().endswith("/mcp")
    assert any(
        "Authentication is disabled for HTTP transport" in record.getMessage()
        for record in caplog.records
    )


def test_http_startup_accepts_mcp_auth_enabled_false_env(monkeypatch) -> None:
    monkeypatch.setenv("MCP_TRANSPORT", "http")
    monkeypatch.setenv("MCP_AUTH_ENABLED", "false")
    config = AppConfig()
    server = make_server(config)

    server.create_mcp_app()

    assert config.server.auth_enabled is False
    assert server.http_endpoint_url().endswith("/mcp")


def test_eager_server_lists_four_weather_tools() -> None:
    config = AppConfig()
    app = make_server(config).create_mcp_app()

    async def list_names() -> set[str]:
        async with Client(app) as client:
            tools = await client.list_tools()
            return {tool.name for tool in tools}

    assert asyncio.run(list_names()) == {
        "get_hourly_weather",
        "get_daily_weather",
        "get_weather_alerts",
        "geocode_location",
    }
