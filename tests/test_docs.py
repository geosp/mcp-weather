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
