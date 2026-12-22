# Notes · Upgrade mcp-service-kit to v0.4.1

## d1

mcp-service-kit v0.4.1 is the latest tag (`main` at the same commit, `23ee415`) and supports
Python 3.11+. Its v0.1.0 → v0.4.1 changes include:

- HTTP with no auth provider refuses startup unless `--no-auth` / `MCP_AUTH_ENABLED=false`.
- MCP is served at FastMCP's default streamable HTTP path `/mcp` (no trailing slash); kit 0.4.1's
  `http_endpoint_url()` reports it. The server sets no custom path.
- Progressive discovery is the default; `--tool-discovery eager` / `MCP_TOOL_DISCOVERY=eager`
  restores a direct tool list.
- Typed tools are validated server-side against `outputSchema`; FastMCP is capped at
  `>=4.1.3,<4.3`.
- Framework errors normalize to `invalid_arguments`, `unknown_tool`, `internal_error`,
  `tool_error`, or `authorization_error`, with bounded messages.

`pyproject.toml` currently pins `mcp-service-kit` at `v0.1.0` in `dependencies` and in
`[project.optional-dependencies].redis`. The lock resolves FastMCP to 4.1.3 today.

## d2

`BaseServerConfig` is a pydantic-settings model. Subclassing it and overriding the field default
keeps environment and CLI precedence because no constructor kwargs are passed. `AppConfig.server`
uses `BaseServerConfig`; switching to the subclass changes the bare default to `eager` while
`MCP_TOOL_DISCOVERY=dynamic` and `--tool-discovery dynamic` still win because
`apply_cli_args_to_environment` sets the environment variable before `AppConfig` is built.

Kit README guidance: eager mode is preferred for small catalogs; dynamic mode hides per-tool
annotations and approval policies from clients and adds a search round trip.

## d3

Current duplicates:

- `mcp_weather/models.py`: `LocationData`, `WeatherRequest`, `ForecastRequest`, `Measurement`,
  `WindData`, `Coordinates`, `LocationInfo`, `CurrentConditions`, `HourlyForecast`,
  `WeatherResponse`.
- `mcp_weather/features/hourly_weather/models.py`: `WeatherRequest`, `CurrentConditions`,
  `HourlyForecast`, `WeatherResponse` (components imported from `shared/models.py`).
- `mcp_weather/shared/models.py`: `Measurement`, `WindData`, `Coordinates`.
- `mcp_weather/features/geocoding/models.py` and `features/geocoding/models.py`: `GeocodingRequest`
  with an unconstrained `location: str` and `GeocodingResponse` with `coordinates: dict[str, float]`.

`WeatherService` imports from `mcp_weather.models`; `GeocodingService` imports `LocationData` from
`mcp_weather.models`; `tests/test_weather_service.py` imports `CurrentConditions` and
`HourlyForecast` from `mcp_weather.models`. The hourly tool originally imported `WeatherResponse`
from the feature module while the service returned `mcp_weather.models.WeatherResponse`, causing a
mypy class mismatch.

Target layout:

- `shared/models.py`: `Measurement`, `WindData`, `Coordinates`, `LocationInfo`, and a
  `LocationRequest(BaseModel)` base holding the location field and whitespace validator.
- `features/hourly_weather/models.py`: `WeatherRequest(LocationRequest)` (or with the same
  validation), `ForecastRequest(WeatherRequest)`, `CurrentConditions`, `HourlyForecast`,
  `WeatherResponse`.
- `features/geocoding/models.py`: `GeocodingRequest(LocationRequest)` and `GeocodingResponse` with
  `coordinates: Coordinates`.
- `mcp_weather/models.py`: `LocationData` (unchanged `to_dict`/`from_dict` cache format) plus
  re-exports of every name that was previously public (`Measurement`, `WindData`, `Coordinates`,
  `LocationInfo`, `WeatherRequest`, `ForecastRequest`, `CurrentConditions`, `HourlyForecast`,
  `WeatherResponse`). Internal imports may use the canonical modules; `tests/test_weather_service.py`
  may keep its imports or switch to the feature module.

## d4

Kit 0.4.1 classification in `src/mcp_service_kit/errors.py`:

- `fastmcp.exceptions.ValidationError` (FastMCP input-schema failure, e.g. missing `location` or a
  non-string) → `invalid_arguments`.
- `ToolError` with `__cause__ is None` → `tool_error`.
- `ToolError` raised from another exception follows the safe-wrapper checks and otherwise becomes
  `internal_error`; `raise ... from e` on provider paths (`weather_service.py`, `geocoding_service.py`)
  therefore must change to `raise ... from None`, keeping `logger.*` detail server-side.
- Unexpected exceptions → `internal_error` with fixed bounded text; raw exception text never goes on
  the wire.
- Output not matching a typed tool's `outputSchema` → `output_validation_failed`.

Both handlers validate location through their request models (empty/whitespace/over-100-character
locations raise `ValidationError`; `geocode_location` currently does not construct a request model
and must start doing so). Handlers catch `ValidationError` and raise `ToolError("Invalid location")`
with `from None`. Provider failures use fixed messages: `"Location not found"`,
`"Geocoding service unavailable"`, `"Weather service unavailable"`; current services interpolate
location or upstream body text. Tools return `WeatherResponse` and `GeocodingResponse` directly,
not dicts; `geocode_location` maps `LocationData` into `GeocodingResponse`.

## d5

`WeatherMCPServer` defines no `create_auth_provider()`. In kit 0.4.1 `create_mcp_app()` raises
`ValueError` when `transport == "http"` and `auth_enabled` is true with no provider; `run()` logs
the error and exits 1. `BaseServerConfig(auth_enabled=True)` remains the default. The repository
documents gateway/network protection and has no Authentik/identity code since `8547d51`.

Current launch paths needing updates: `compose.yaml` command (host port 3001, container 3000);
`run-server.sh`; args in `examples/kubernetes/manifests/mcp-dynamic/02-deployment.yaml` and
`examples/kubernetes/weather-mcp-mcp.yml`; `.vscode/mcp.json` URL currently ends in `/mcp/`.
They add `--no-auth` only; `MCP_TOOL_DISCOVERY` env gets an `eager` default in compose and the
Kubernetes manifests so env/CLI overrides (`dynamic`) still work (no `--tool-discovery` CLI flag).
Other docs with stale HTTP launch guidance include `setup-dev.sh`, `test-mcp.sh`, and the
Kubernetes READMEs. `examples/kubernetes/weather-mcp-mcp.yml` also embeds a VS Code config that
runs HTTP without `--no-auth` and points at a URL without `/mcp`.

## d6

The current suite has 13 tests in `tests/test_weather_service.py` and
`tests/test_geocoding_service.py` (helper tests using `NullStore`) plus 41 tests in
`tests/test_ci_gate.py`: 54 total. `dependency-groups.dev` lacks `pytest-asyncio`; the optional
`[project.optional-dependencies].dev` has it, but CI installs the dependency group. Add
`pytest-asyncio` to the group and set `asyncio_mode = "auto"`; the optional dev duplication can
stay or be trimmed later.

Tool tests build the FastMCP app with `WeatherMCPService.register_mcp_tools()` or the server's
`create_mcp_app()`, exchange calls through the in-process FastMCP client, and monkeypatch
`WeatherService.get_weather` / `GeocodingService.get_location_coordinates` to return models or
raise. To prove no outbound HTTP, patch the imported names actually bound in each module
(`mcp_weather.weather_service.ClientSession`, `mcp_weather.geocoding_service.ClientSession`,
`mcp_weather.features.geocoding.tool.ClientSession`) or the fetch sites, plus a self-test that an
unguarded attempt raises. Contract assertions read only `isError`, `structuredContent`, and
`outputSchema`.

Cache tests use `WeatherMCPService._create_cache()` with `MemoryStore` and `NullStore` (and
`WEATHER_CACHE_BACKEND=none`/`memory`) plus geocoding cache hit/miss using a monkeypatched
geocoder. A small version test reads `importlib.metadata` for mcp-service-kit and FastMCP.
