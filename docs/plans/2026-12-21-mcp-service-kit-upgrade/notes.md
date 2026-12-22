# Notes · Upgrade mcp-service-kit to v0.4.1

## d1

mcp-service-kit v0.4.1 is the latest tag (`main` is at the same commit, `23ee415`) and supports
Python 3.11+. Its release notes for v0.1.0 → v0.4.1 record these relevant changes:

- HTTP with no auth provider refuses to start unless `--no-auth` / `MCP_AUTH_ENABLED=false`.
- MCP is served at `/mcp` with no trailing slash.
- Progressive discovery is the default; `--tool-discovery eager` / `MCP_TOOL_DISCOVERY=eager`
  restores a direct tool list.
- Typed tools are validated server-side against `outputSchema`; `fastmcp` is capped at
  `>=4.1.3,<4.3`.
- Framework failures are normalized to `invalid_arguments`, `unknown_tool`, `internal_error`,
  `tool_error`, or `authorization_error`, with bounded messages.

Current dependency evidence: `pyproject.toml` pins `mcp-service-kit` at `v0.1.0` in `dependencies`
and in `[project.optional-dependencies].redis`. The lock resolves FastMCP to 4.1.3 today.

## d2

`BaseServerConfig` is a pydantic-settings model. Subclassing it and overriding the field default
keeps environment and CLI precedence because the code does not pass constructor kwargs. The
existing `AppConfig.server` uses `BaseServerConfig`; switching to the subclass changes the bare
default to `eager` while `MCP_TOOL_DISCOVERY=dynamic` and `--tool-discovery dynamic` still win
(`apply_cli_args_to_environment` sets the environment variable before `AppConfig` is built).

Kit README guidance: eager mode is preferred for small catalogs; dynamic mode hides per-tool
annotations and approval policies from clients and doubles middleware passes.

## d3

Current duplicates:

- `mcp_weather/models.py` defines `LocationData`, `WeatherRequest`, `Measurement`, `WindData`,
  `Coordinates`, `LocationInfo`, `CurrentConditions`, `HourlyForecast`, `WeatherResponse`.
- `mcp_weather/features/hourly_weather/models.py` redefines `WeatherRequest`, `CurrentConditions`,
  `HourlyForecast`, `WeatherResponse`, and imports components from `mcp_weather/shared/models.py`.
- `mcp_weather/shared/models.py` defines `Measurement`, `WindData`, `Coordinates`.
- `mcp_weather/features/geocoding/models.py` defines `GeocodingRequest` and `GeocodingResponse`
  (coordinates currently a `dict[str, float]`).

`WeatherService` imports from `mcp_weather.models`, while the hourly tool imported
`WeatherResponse` from the feature module in the original code, causing a mypy class mismatch.
Target layout: components in `shared/models.py`; feature request/response models in
`features/*/models.py`; `LocationData` stays available from `mcp_weather.models` (with its
`to_dict`/`from_dict` cache format unchanged); `mcp_weather.models` re-exports `WeatherResponse`
from the hourly feature for existing imports.

## d4

Kit 0.4.1 classification in `src/mcp_service_kit/errors.py`:

- `fastmcp.exceptions.ValidationError` (argument schema failures) → `invalid_arguments`.
- `ToolError` with no explicit `__cause__` → `tool_error`; `ToolError` raised from another
  exception goes through the safe-wrapper checks and otherwise becomes `internal_error`.
- Unexpected exceptions → `internal_error` with fixed bounded text; raw exception text is never
  returned on the wire.
- Output not matching a typed tool's `outputSchema` → `output_validation_failed`.

Current tool code returns `dict[str, Any]` (via `model_dump()` in the weather tool and a manual
dict in geocoding) and re-raises `ValueError`, so no outputSchema validation applies. New tool
handlers return the Pydantic models directly. Request validation failures (empty/whitespace/
over-100-character location) and not-found/upstream failures use fixed messages such as
`"Invalid location"`, `"Location not found"`, `"Geocoding service unavailable"`, or
`"Weather service unavailable"`; logging keeps the diagnostic detail server-side. The geocoding
and weather services currently interpolate locations or the first 100 characters of upstream
response text into `ToolError`; those messages become fixed.

## d5

`WeatherMCPServer` defines no `create_auth_provider()`. In kit 0.4.1, `create_mcp_app()` raises
`ValueError` when `transport == "http"` and `auth_enabled` is true with no provider; `run()` logs
the error and exits 1. `BaseServerConfig(auth_enabled=True)` remains the default. The repository
already documents gateway/network protection and has no Authentik/identity code after commit
`8547d51`.

Current launch paths that need flags: `compose.yaml` command; `run-server.sh`; the args in
`examples/kubernetes/manifests/mcp-dynamic/02-deployment.yaml` and
`examples/kubernetes/weather-mcp-mcp.yml`; `.vscode/mcp.json` URL currently ends in `/mcp/`.

## d6

The current suite has 13 synchronous tests for `WeatherService` and `GeocodingService` helpers and
54 tests for the CI gate, using `NullStore` from py-key-value. `dependency-groups.dev` does not
include `pytest-asyncio`; the optional `[project.optional-dependencies].dev` does, but CI runs
`uv sync --locked` which installs the dependency group. Add `pytest-asyncio` to the group and set
`asyncio_mode = "auto"` before async tests.

Tool tests build the FastMCP app with `WeatherMCPService.register_mcp_tools()` or
`WeatherMCPServer.create_mcp_app()`, exchange calls through the in-process FastMCP client, and
monkeypatch `WeatherService.get_weather` / `GeocodingService.get_location_coordinates` to return
models or raise. A fixture replaces `aiohttp.ClientSession` (or the fetch sites) with a guard that
fails the test on construction or use, proving the suite performs no outbound HTTP. Contract
assertions read only `isError`, `structuredContent`, and `outputSchema`, matching the kit
contract client recipe.
