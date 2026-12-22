import os

from mcp_service_kit.server import apply_cli_args_to_environment, create_standard_cli_parser

from mcp_weather.config import AppConfig, WeatherServerConfig


def test_server_defaults_to_eager_discovery_with_auth_enabled(monkeypatch) -> None:
    monkeypatch.delenv("MCP_TOOL_DISCOVERY", raising=False)
    monkeypatch.delenv("MCP_AUTH_ENABLED", raising=False)

    config = AppConfig()

    assert isinstance(config.server, WeatherServerConfig)
    assert config.server.tool_discovery == "eager"
    assert config.server.auth_enabled is True


def test_env_overrides_discovery_to_dynamic(monkeypatch) -> None:
    monkeypatch.setenv("MCP_TOOL_DISCOVERY", "dynamic")

    assert AppConfig().server.tool_discovery == "dynamic"


def test_cli_flag_overrides_discovery_to_dynamic(monkeypatch) -> None:
    monkeypatch.setattr(os, "environ", os.environ.copy())
    monkeypatch.delenv("MCP_TOOL_DISCOVERY", raising=False)
    parser = create_standard_cli_parser("Test Weather MCP Server")
    args = parser.parse_args(["--tool-discovery", "dynamic"])

    apply_cli_args_to_environment(args)

    assert AppConfig().server.tool_discovery == "dynamic"
