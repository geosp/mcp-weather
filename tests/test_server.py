import logging

import pytest
from mcp_service_kit.server import apply_cli_args_to_environment, create_standard_cli_parser

from mcp_weather.config import AppConfig, WeatherServerConfig
from mcp_weather.server import WeatherMCPServer, WeatherMCPService


def make_server(config: AppConfig) -> WeatherMCPServer:
    service = WeatherMCPService(config)
    service.initialize()
    return WeatherMCPServer(config.server, service)


def test_http_startup_refuses_auth_enabled_without_provider(monkeypatch) -> None:
    monkeypatch.delenv("MCP_TRANSPORT", raising=False)
    monkeypatch.delenv("MCP_AUTH_ENABLED", raising=False)
    config = AppConfig()
    server_config = WeatherServerConfig(transport="http", auth_enabled=True)
    config = config.model_copy(update={"server": server_config})

    with pytest.raises(ValueError, match="auth enabled"):
        make_server(config).create_mcp_app()


def test_http_startup_accepts_no_auth_cli_flag(monkeypatch, caplog) -> None:
    monkeypatch.delenv("MCP_TRANSPORT", raising=False)
    monkeypatch.delenv("MCP_AUTH_ENABLED", raising=False)
    monkeypatch.delenv("MCP_TOOL_DISCOVERY", raising=False)
    parser = create_standard_cli_parser("Test Weather MCP Server")
    args = parser.parse_args(["--mode", "http", "--no-auth"])

    apply_cli_args_to_environment(args)
    config = AppConfig()
    caplog.set_level(logging.WARNING, logger="mcp_service_kit.server")
    server = make_server(config)

    app = server.create_mcp_app()

    assert app is not None
    assert config.server.auth_enabled is False
    assert server.http_endpoint_url().endswith("/mcp")
    assert any(
        "Authentication is disabled for HTTP transport" in record.getMessage()
        for record in caplog.records
    )


def test_http_startup_accepts_mcp_auth_enabled_false_env(monkeypatch) -> None:
    monkeypatch.setenv("MCP_TRANSPORT", "http")
    monkeypatch.setenv("MCP_AUTH_ENABLED", "false")
    monkeypatch.delenv("MCP_TOOL_DISCOVERY", raising=False)
    config = AppConfig()

    server = make_server(config)
    app = server.create_mcp_app()

    assert app is not None
    assert config.server.auth_enabled is False
    assert server.http_endpoint_url().endswith("/mcp")
