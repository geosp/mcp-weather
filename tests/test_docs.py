import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

LAUNCH_DOCS = [
    "README.md",
    "QUICKSTART.md",
    "examples/README.md",
    "examples/kubernetes/README.md",
    "examples/kubernetes/manifests/README.md",
    "examples/kubernetes/manifests/mcp-dynamic/README.md",
    "mcp_weather/features/hourly_weather/instructions.md",
    "mcp_weather/features/daily_weather/instructions.md",
    "mcp_weather/features/weather_alerts/instructions.md",
    "mcp_weather/features/geocoding/instructions.md",
]


def test_launch_docs_have_no_stale_patterns() -> None:
    for relative in LAUNCH_DOCS:
        text = (ROOT / relative).read_text()
        assert "/mcp/" not in text, relative
        assert "Dictionary" not in text, relative
        assert re.search(r"\bMIT\b", text) is None, relative


def test_quickstart_license_is_unlicense() -> None:
    text = (ROOT / "QUICKSTART.md").read_text()
    assert "## License" in text
    assert "Unlicense" in text


def test_readme_documents_upgraded_interface() -> None:
    text = (ROOT / "README.md").read_text()
    for term in [
        "/mcp",
        "--no-auth",
        "MCP_AUTH_ENABLED",
        "MCP_TOOL_DISCOVERY",
        "--tool-discovery",
        "structuredContent",
        "invalid_arguments",
        "tool_error",
        "internal_error",
    ]:
        assert term in text, term


def test_client_script_uses_structured_content_and_mcp_default() -> None:
    text = (ROOT / "tools/test_weather_mcp_client.py").read_text()
    assert "structured_content" in text
    assert "is_error" in text
    assert 'http://localhost:3000/mcp"' in text
    assert "/mcp/" not in text


def test_hourly_instructions_document_rolling_units_and_metadata() -> None:
    text = (ROOT / "mcp_weather/features/hourly_weather/instructions.md").read_text()
    for term in [
        "hours",
        "1-48",
        "units",
        "auto",
        "unit_system",
        "requested_hours",
        "retrieved_at",
        "current_age_seconds",
        "request_id",
        "current_source",
        "forecast_source",
        "weather_code",
        "is_day",
        "offset-aware",
        "interval ending at the timestamp",
        "already elapsed interval",
    ]:
        assert term in text, term


def test_geocoding_instructions_document_request_id() -> None:
    text = (ROOT / "mcp_weather/features/geocoding/instructions.md").read_text()
    assert "request_id" in text


def test_daily_instructions_document_horizon_units_and_limitations() -> None:
    text = (ROOT / "mcp_weather/features/daily_weather/instructions.md").read_text()
    for term in [
        "1-16",
        "default 7",
        "including today",
        "most severe",
        "official alert",
        "precipitation_probability_max",
        "maximum hourly precipitation probability",
        "not the probability of precipitation at any time during the entire day",
        "fixed UTC offset",
        "daylight-saving",
        "provider's intended calendar dates",
        "sunrise and sunset instants are converted with IANA timezone rules",
        "Today's aggregate can include earlier hours",
        "Longer-range forecasts are less certain",
        "requested_days",
        "unit_system",
        "forecast_source",
        "request_id",
        "Missing measurements are null",
        'must not be used to claim "no alerts"',
    ]:
        assert term in text, term


def test_alert_instructions_document_status_coverage_and_limits() -> None:
    text = " ".join(
        (ROOT / "mcp_weather/features/weather_alerts/instructions.md").read_text().split()
    )
    for term in [
        "get_weather_alerts",
        "status",
        "success",
        "unavailable",
        "unsupported",
        "coverage",
        "fixed scope",
        "not exhaustive of all official products",
        "no active alerts",
        "issuing authority",
        "alerts is null",
        "ends",
        "expires",
        "onset",
        "null",
        "request_id",
        "2 MiB",
        "15s",
        "10s total",
        "5s connect",
        "fresh geocoding",
        "not cached",
        "warnings",
        "severe-weather",
        "safety",
        "briefing",
        'must not be used to claim "no alerts"',
    ]:
        assert term in text, term


def test_alert_guidance_in_forecast_and_server_instructions() -> None:
    from mcp_weather.config import AppConfig
    from mcp_weather.server import WeatherMCPServer, WeatherMCPService

    config = AppConfig()
    server = WeatherMCPServer(config.server, WeatherMCPService(config))
    for label, text in [
        ("hourly", (ROOT / "mcp_weather/features/hourly_weather/instructions.md").read_text()),
        ("daily", (ROOT / "mcp_weather/features/daily_weather/instructions.md").read_text()),
        ("server", server.instructions),
    ]:
        assert "get_weather_alerts" in text, label
        assert "unavailable" in text, label
        assert "unsupported" in text, label
        assert "no alerts" in text, label
        assert "warnings" in text, label
        assert "severe" in text.lower(), label
        assert "safety" in text, label
        assert "briefing" in text, label
    assert "success" in server.instructions
    assert "no active alerts" in server.instructions
    description = server.service_description
    assert "get_weather_alerts" in description
    for term in ["warnings", "severe", "safety", "briefing"]:
        assert term in description.lower(), term


def test_module_readmes_and_compose_reference_all_features() -> None:
    for relative in [
        "mcp_weather/README.md",
        "mcp_weather/features/README.md",
    ]:
        text = (ROOT / relative).read_text()
        for feature in ["hourly_weather", "daily_weather", "weather_alerts", "geocoding"]:
            assert feature in text, (relative, feature)
    shared = (ROOT / "mcp_weather/shared/README.md").read_text()
    for component in ["time_utils", "units", "correlation", "http_utils"]:
        assert component in shared, component
    compose = (ROOT / "compose.yaml").read_text()
    for variable in [
        "WEATHER_NWS_ALERTS_URL",
        "WEATHER_NWS_POINTS_URL",
        "WEATHER_NWS_USER_AGENT",
    ]:
        assert variable in compose, variable
