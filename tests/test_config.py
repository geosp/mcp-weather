import os

from mcp_service_kit.server import apply_cli_args_to_environment, create_standard_cli_parser

from mcp_weather import __version__
from mcp_weather.config import AppConfig, WeatherAPIConfig, WeatherServerConfig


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


def test_nws_config_defaults_and_env_overrides(monkeypatch) -> None:
    for variable in [
        "WEATHER_NWS_ALERTS_URL",
        "WEATHER_NWS_POINTS_URL",
        "WEATHER_NWS_USER_AGENT",
    ]:
        monkeypatch.delenv(variable, raising=False)

    defaults = WeatherAPIConfig()
    assert defaults.nws_alerts_url == "https://api.weather.gov/alerts/active"
    assert defaults.nws_points_url == "https://api.weather.gov/points"
    assert defaults.nws_user_agent == (
        f"mcp-weather/{__version__} (https://github.com/geosp/mcp-weather)"
    )

    monkeypatch.setenv("WEATHER_NWS_ALERTS_URL", "https://alerts.example/active")
    monkeypatch.setenv("WEATHER_NWS_POINTS_URL", "https://points.example/points")
    monkeypatch.setenv("WEATHER_NWS_USER_AGENT", "test-agent/1.0")
    overridden = WeatherAPIConfig()
    assert overridden.nws_alerts_url == "https://alerts.example/active"
    assert overridden.nws_points_url == "https://points.example/points"
    assert overridden.nws_user_agent == "test-agent/1.0"


def test_nws_user_agent_matches_installed_package_metadata(monkeypatch) -> None:
    from importlib.metadata import version

    import mcp_weather

    monkeypatch.delenv("WEATHER_NWS_USER_AGENT", raising=False)
    assert mcp_weather.__version__ == version("mcp-weather")
    assert WeatherAPIConfig().nws_user_agent == (
        f"mcp-weather/{mcp_weather.__version__} (https://github.com/geosp/mcp-weather)"
    )


def test_nws_user_agent_uses_package_version_fallback(monkeypatch) -> None:
    monkeypatch.delenv("WEATHER_NWS_USER_AGENT", raising=False)
    monkeypatch.setattr("mcp_weather.__version__", "0.0.0")

    assert WeatherAPIConfig().nws_user_agent == (
        "mcp-weather/0.0.0 (https://github.com/geosp/mcp-weather)"
    )
