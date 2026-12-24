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


def test_readme_documents_four_tool_contract_units_alerts_and_limits() -> None:
    text = " ".join((ROOT / "README.md").read_text().split())
    for term in [
        "get_hourly_weather",
        "get_daily_weather",
        "get_weather_alerts",
        "geocode_location",
        "metric",
        "imperial",
        "auto",
        "unit_system",
        "rolling",
        "1-48",
        "1-16",
        "default 7",
        "offset-aware",
        "success",
        "unavailable",
        "unsupported",
        (
            "US National Weather Service active alerts by point (county and forecast zones); "
            "not exhaustive of all official products"
        ),
        "severity",
        "urgency",
        "ends",
        "expires",
        "Future-onset",
        "no active alerts",
        "never infer an all-clear",
        "up to three uncached upstream requests",
        "fresh geocoding",
        "never cached",
        "bounded",
        "2 MiB",
        "15s",
        "10s total",
        "5s connect",
        "WEATHER_NWS_ALERTS_URL",
        "WEATHER_NWS_POINTS_URL",
        "WEATHER_NWS_USER_AGENT",
        "https://api.weather.gov/alerts/active",
        "https://api.weather.gov/points",
        "mcp-weather/0.5.0 (https://github.com/geosp/mcp-weather)",
        "geocoding-api.open-meteo.com",
        "api.weather.gov",
        "api.open-meteo.com",
        "retrieved_at",
        "forecast_source",
        "data_source",
        "current_source",
        "request_id",
        "Nullable",
        "fixed request-time UTC offset",
        "DST",
        "not exhaustive",
        "malformed geocoding",
        "v0.5.0",
        "get_instructions",
    ]:
        assert term in text, term
    readme = (ROOT / "README.md").read_text()
    assert "v0.4.0" not in readme
    assert "async def get_hourly_weather(location: str)" not in readme
    assert "weather_alerts_service.py # NWS" in readme


def test_quickstart_documents_four_tools_and_nws_defaults() -> None:
    text = " ".join((ROOT / "QUICKSTART.md").read_text().split())
    for term in [
        "get_hourly_weather",
        "get_daily_weather",
        "get_weather_alerts",
        "geocode_location",
        "metric",
        "imperial",
        "auto",
        "get_instructions",
        "WEATHER_NWS_ALERTS_URL",
        "WEATHER_NWS_POINTS_URL",
        "WEATHER_NWS_USER_AGENT",
        "https://api.weather.gov/alerts/active",
        "https://api.weather.gov/points",
        "mcp-weather/0.5.0 (https://github.com/geosp/mcp-weather)",
        "up to three uncached upstream requests",
        "success",
        "unavailable",
        "unsupported",
    ]:
        assert term in text, term
    assert "v0.4.0" not in (ROOT / "QUICKSTART.md").read_text()


def test_examples_and_manifests_document_nws_defaults_and_version() -> None:
    for relative in [
        "examples/README.md",
        "examples/kubernetes/README.md",
        "examples/kubernetes/manifests/README.md",
        "examples/kubernetes/manifests/mcp-dynamic/README.md",
    ]:
        text = " ".join((ROOT / relative).read_text().split())
        for term in [
            "WEATHER_NWS_ALERTS_URL",
            "https://api.weather.gov/alerts/active",
            "WEATHER_NWS_POINTS_URL",
            "https://api.weather.gov/points",
            "WEATHER_NWS_USER_AGENT",
            "mcp-weather/0.5.0 (https://github.com/geosp/mcp-weather)",
            "v0.5.0",
            "api.weather.gov",
        ]:
            assert term in text, (relative, term)
        assert "v0.4.0" not in text, relative
    dynamic_readme = (ROOT / "examples/kubernetes/manifests/mcp-dynamic/README.md").read_text()
    assert "Open-Meteo API + NWS API (api.weather.gov)" in dynamic_readme
    for relative in [
        "examples/kubernetes/manifests/mcp-dynamic/02-deployment.yaml",
        "examples/kubernetes/weather-mcp-mcp.yml",
    ]:
        text = (ROOT / relative).read_text()
        assert "WEATHER_NWS_ALERTS_URL" in text
        assert "https://api.weather.gov/alerts/active" in text
        assert "WEATHER_NWS_POINTS_URL" in text
        assert "https://api.weather.gov/points" in text
        assert "WEATHER_NWS_USER_AGENT" in text
    compose = (ROOT / "compose.yaml").read_text()
    for term in [
        "WEATHER_NWS_ALERTS_URL",
        "WEATHER_NWS_POINTS_URL",
        "WEATHER_NWS_USER_AGENT",
        "https://api.weather.gov/alerts/active",
        "https://api.weather.gov/points",
        "mcp-weather/0.5.0 (https://github.com/geosp/mcp-weather)",
        "v0.5.0",
        "up to three uncached upstream requests",
    ]:
        assert term in compose, term
    assert "v0.4.0" not in compose


def test_agents_documents_ci_pinned_relock_command() -> None:
    text = (ROOT / "AGENTS.md").read_text()
    assert "uvx --from uv==0.13.5 uv lock" in text
    assert "2026-12-22-forecast-alerts-units" in text


def test_agents_status_matches_v050_plan_status() -> None:
    agents = (ROOT / "AGENTS.md").read_text()
    plan = (ROOT / "docs/plans/2026-12-22-forecast-alerts-units/plan.md").read_text()
    status_match = re.search(r"^status:\s*(\S+)\s*$", plan, re.MULTILINE)
    assert status_match is not None
    plan_status = status_match.group(1).strip('"')
    marker = "docs/plans/2026-12-22-forecast-alerts-units/`"
    assert marker in agents
    tail = agents.split(marker, 1)[1].split(".", 1)[0]
    if plan_status in {"done", "closed"}:
        assert "is closed" in tail
        assert "| 04 | Docs, release, live verification, and final review | done | 4/4 |" in plan
    else:
        assert "is in progress" in tail and "is closed" not in tail


def test_decision_log_records_alert_departure_and_adr_review() -> None:
    text = (ROOT / "docs/decision-log.md").read_text()
    assert "Alert provider failures return typed `unavailable`" in text
    assert "2026-12-21 provider mapping" in text
    assert "2026-12-22 timeout/malformed-provider" in text
    assert "Close-time ADR review for the v0.5.0 plan" in text
    assert "no superseding ADR is opened" in text


def test_demo_record_has_required_fields_and_status_coverage() -> None:
    text = (ROOT / "docs/demos/2026-12-22-forecast-alerts-units/README.md").read_text()
    for term in [
        "**Result:** pass",
        "**Machine:**",
        "**Versions:**",
        "**Who ran it:**",
        "## Commands",
        "## Observations",
        "`success` (empty)",
        "`unsupported`",
        "`unavailable`",
        "9177",
        "3367",
        "2.726",
        "<= 4x",
        "12 hourly entries",
        "357 passed",
    ]:
        assert term in text, term


def test_client_script_exercises_all_four_tools_and_alert_status() -> None:
    text = (ROOT / "tools/test_weather_mcp_client.py").read_text()
    for term in [
        "get_hourly_weather",
        "get_daily_weather",
        "get_weather_alerts",
        "geocode_location",
        "unit_system",
        "request_id",
        "status",
        "unavailable",
        "unsupported",
        "Alerts could not be checked",
    ]:
        assert term in text, term


def test_module_readmes_and_compose_have_no_stale_launch_patterns() -> None:
    for relative in [
        "mcp_weather/README.md",
        "mcp_weather/features/README.md",
        "mcp_weather/shared/README.md",
        "compose.yaml",
    ]:
        text = (ROOT / relative).read_text()
        assert "/mcp/" not in text, relative
        assert "exposes two tools" not in text, relative
        assert "get_hourly_weather(location) and geocode_location" not in text, relative
    for relative in ["mcp_weather/README.md", "mcp_weather/features/README.md", "compose.yaml"]:
        text = (ROOT / relative).read_text()
        assert "0.5.0" in text, relative
        assert "v0.4.0" not in text, relative
