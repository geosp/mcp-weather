# Weather MCP Server - Project Structure

An MCP server that provides hourly and daily weather forecasts and geocoding via the free
Open-Meteo API, plus authoritative US National Weather Service (NWS) active weather alerts.
It is built on [mcp-service-kit](https://github.com/geosp/mcp-service-kit), which supplies the
server base classes, CLI and configuration.

## Tools and Contracts

The server exposes four tools. Results are typed `structuredContent` validated against each
tool's output schema; failures use the kit structured error envelope (`invalid_arguments`,
`tool_error`, or `internal_error`).

| Tool | Inputs | Horizon / bounds | Units | Notes |
| --- | --- | --- | --- | --- |
| `get_hourly_weather` | `location`, `hours`, `units` | 1-48 hours, default 12; rolling upcoming local-hour horizon | `metric`, `imperial`, or explicit `auto` | Current conditions plus upcoming hourly records; timestamps offset-aware; nullable weather/time fields |
| `get_daily_weather` | `location`, `days`, `units` | 1-16 days, default 7 | `metric`, `imperial`, or explicit `auto` | Daily aggregates; `date` uses provider request-time offset; sunrise/sunset use IANA timezone; no `current_source` |
| `get_weather_alerts` | `location` | US NWS point coverage | n/a | Typed `success`, `unavailable`, or `unsupported`; `alerts` is null unless `success`; up to three uncached upstream requests |
| `geocode_location` | `location` | n/a | n/a | Cached location resolution with `request_id` |

### Units and timestamps

- Units are explicit: `metric` (default), `imperial`, or explicit opt-in `auto` (`auto` uses
  imperial for US country codes/legacy US country names and metric otherwise). Each result
  reports the effective `unit_system`, and each numeric field reports its display unit and
  preserves provider precision. Raw provider unit metadata is validated before relabeling;
  mismatches fail internally rather than silently mislabeling values.
- `retrieved_at` is UTC RFC 3339 `Z`; hourly/current timestamps are offset-aware in the resolved
  IANA timezone; daily `date` labels preserve the provider's intended local calendar date while
  `sunrise`/`sunset` are converted with IANA rules. Nullable `weather`, `weather_code`, and
  current `time` fields preserve missing values; unknown WMO codes render as `Unknown (<code>)`.
- Forecast responses include provenance (`forecast_source`, `data_source`; daily omits
  `current_source`); all four successful and typed alert results include `request_id`; responses
  include `timezone`, resolved `coordinates`, and `requested_hours`/`requested_days` or
  `provider`/`coverage` for alerts.

### Weather alert status and safety semantics

- `get_weather_alerts` returns `status`: `success` (verified NWS point support and active-alert
  lookup completed; `alerts` is a list, possibly empty), `unavailable` (support could not be
  verified or the lookup failed/timed out/malformed/oversized; `alerts` is null), or
  `unsupported` (valid NWS `InvalidPoint` Problem Details; `coverage.supported` is false and
  `alerts` is null).
- `coverage` identifies provider `NWS` and fixed scope:
  "US National Weather Service active alerts by point (county and forecast zones); not
  exhaustive of all official products". Missing/invalid optional metadata
  (`office`/`forecast_zone`/`county`) does not invalidate support; `timezone` is resolved from
  valid `/points` `timeZone`, then valid location IANA timezone, else null.
- Alert records preserve official `id`, `event`, `severity`, `urgency`, `certainty`, `headline`,
  `description`, `instruction`, `area_desc`, `status`, `message_type`, `sent`, `effective`,
  `onset`, `ends`, `expires`, `sender_name`, `source_url` (`web`), and `source_id` (`@id` else
  feature id) without truncation; geometry is not returned. Results are ordered by severity rank
  (Extreme, Severe, Moderate, Minor, missing/empty/`unknown`, then other casefold), urgency rank
  (Immediate, Expected, Future, Past, missing/empty/`unknown`, then other), alert id casefold,
  then provider order. Future-onset watches and distinct `ends` vs `expires` are retained; `ends`
  is expected event end while `expires` is information expiry.
- Never say "no active alerts" unless `status` is `success` with an empty `alerts` list; never
  infer an all-clear from `get_hourly_weather` or `get_daily_weather`, which contain no alert
  data. Use the issuing authority's guidance and report scoped coverage rather than promising
  exhaustive safety information. A typed `unavailable`/`unsupported` result means alerts could
  not be checked, not that conditions are safe.
- Alerts are not cached. Each alert call performs up to three uncached upstream requests: one
  fresh geocoding lookup (bypassing and leaving the geocoding cache untouched) plus up to two
  NWS requests (`/points/{lat},{lon}` then `/alerts/active?point=lat,lon`). Zero NWS requests
  occur when location validation or geocoding fails. NWS requests send the configured
  `User-Agent` and `Accept: application/geo+json`, use per-request 10s total / 5s connect
  timeouts, one overall 15s deadline, and a 2 MiB bounded response cap; oversized responses are
  treated as `unavailable`, never truncated.

### Limitations

- Daily aggregates use Open-Meteo's fixed request-time UTC offset and 24-hour windows rather
  than tracking DST transitions within the horizon. Daily `date` labels preserve the provider's
  intended calendar dates; sunrise/sunset instants use IANA rules. Horizons crossing a DST
  transition can have shifted provider aggregation windows; this limitation is documented in
  the daily tool instructions and is not corrected by client re-aggregation.
- NWS coverage is scoped to US county and forecast zones and does not include every official
  product (for example SPC SEL text). It is not a global alert provider.
- Alert provider outages/malformed payloads return typed `unavailable`; invalid location or
  geocoding failures raise `tool_error`; malformed geocoding data and unexpected bugs return
  `internal_error`. Geolocation timezone may be null when unresolved.
- Hourly/daily forecasts are Open-Meteo model forecasts, not station observations or official
  warnings; daily weather codes represent the day's most severe forecast condition.

> **Building your own MCP server?** Start from
> [mcp-service-kit](https://github.com/geosp/mcp-service-kit) rather than this repository.
> This project is just one service built on top of it.

## Installation

### Prerequisites

- Python 3.11 or higher
- [uv](https://docs.astral.sh/uv/) package manager
- Redis server (optional - only if you choose the Redis cache backend)

### Install from Source

```bash
# Clone the repository
git clone https://github.com/geosp/mcp-weather.git
cd mcp-weather

# Install in development mode (pulls mcp-service-kit v0.4.1 from GitHub)
uv sync --locked
# Version 0.5.0 adds daily forecasts, authoritative NWS alerts, units/auto, and typed outputs

# Or, to use Redis as the cache backend
uv sync --locked --extra redis

# Verify installation
uv run mcp-weather --help
```

### Configuration

All settings come from environment variables. A `.env` file in the working directory is loaded
automatically:

```bash
# Server (HTTP transport); Compose uses MCP_PORT as host port (default 3001)
# MCP_HOST=0.0.0.0
# MCP_PORT=3000

# Optional: cache geocoding results in Redis instead of in memory
# (needs the [redis] extra)
WEATHER_CACHE_BACKEND=redis
MCP_REDIS_HOST=localhost
MCP_REDIS_PORT=6379
```

Geocoding results are cached in memory by default, so no Redis is needed. With
`WEATHER_CACHE_BACKEND=redis`, the cache is shared between processes and survives restarts; if
Redis is unreachable the server keeps working without caching (a single warning is logged).

NWS settings (defaults shown) are optional overrides:

```bash
# WEATHER_NWS_ALERTS_URL=https://api.weather.gov/alerts/active
# WEATHER_NWS_POINTS_URL=https://api.weather.gov/points
# WEATHER_NWS_USER_AGENT="mcp-weather/0.5.0 (https://github.com/geosp/mcp-weather)"
```

The default `WEATHER_NWS_USER_AGENT` is derived from the installed package version
(`mcp-weather/{version} (https://github.com/geosp/mcp-weather)`, falling back to `0.0.0` when
package metadata is unavailable). Alert lookups require outbound access to
`geocoding-api.open-meteo.com` (fresh geocoding) and `api.weather.gov`; forecast lookups use
`geocoding-api.open-meteo.com` and `api.open-meteo.com`. No API key is required for Open-Meteo
or NWS. See the [Environment Variables Reference](#environment-variables-reference) for the full list.

### Run with Docker Compose

[compose.yaml](compose.yaml) runs the server over HTTP using the published runner image
(`ghcr.io/geosp/mcp-weather`, built from the [Dockerfile](Dockerfile)), so nothing is built locally:

```bash
docker compose up -d            # MCP endpoint: http://localhost:3001/mcp
docker compose logs -f
docker compose down
```

`MCP_WEATHER_VERSION` (in the shell or `.env`) picks the code that runs:

| `MCP_WEATHER_VERSION` | Runs |
|---|---|
| unset (default) | This checkout, mounted read-only, with the versions pinned in `uv.lock`. Code edits take effect on `docker compose restart`. |
| a release tag, e.g. `v0.5.0` | That tag from GitHub, the same way the Kubernetes manifests run it |

Other settings: `MCP_PORT` (host port, default `3001`), `LOG_LEVEL`, and `MCP_PUBLISH_ADDR`. The
server has no authentication, so it is published on `127.0.0.1` only; set
`MCP_PUBLISH_ADDR=0.0.0.0` to expose it on the network.

## Understanding the Model Context Protocol (MCP)

### What is MCP?

The Model Context Protocol (MCP) is a specification for enabling AI assistants like GitHub Copilot to interact with external tools and services. MCP allows AI models to extend their capabilities beyond their training data by connecting to real-time data sources and services.

Key concepts of MCP:
- **Tools**: Functions that an AI assistant can call to retrieve information or perform actions
- **Standardized Interface**: Consistent patterns for tool registration, invocation, and response handling
- **Dynamic Interaction**: AI models can retrieve and use external data during a conversation
- **Stateful Context**: Tools can maintain state between invocations

### Transport Methods: stdio vs. HTTP

MCP supports two primary transport methods, each with different characteristics:

**stdio (Standard Input/Output):**
- **Direct Process Communication**: The AI assistant launches the MCP server as a subprocess
- **Low Latency**: Communication happens through direct pipes without network overhead
- **Simple Setup**: No network configuration required
- **Local Only**: Limited to running on the same machine as the AI client

**HTTP:**
- **Network-Based**: Communication over standard HTTP/HTTPS protocols
- **Remote Access**: MCP servers can run anywhere on the network
- **Scalability**: Allows for load balancing and horizontal scaling
- **Production Ready**: Suitable for deployments serving multiple clients (behind a gateway)

### Stateful vs. Stateless Approaches

**Stateless:**
- **Request-Response Model**: Each tool invocation is a completely independent transaction
- **No Server-Side Session**: The server doesn't maintain client-specific state between requests
- **Simplicity**: Easier to scale horizontally and reason about
- **Weather MCP Example**: Our implementation is stateless, with each weather request containing all needed context

**Stateful:**
- **Session-Based**: The server maintains session state for each client
- **Context Preservation**: Information from previous interactions can influence current responses
- **Memory Usage**: Requires server-side storage for session data

### How Our Weather Service Works

The service exposes four tools to AI assistants:

- `get_hourly_weather(location, hours=12, units="metric")` - current conditions and the upcoming
  rolling hourly horizon (1-48 hours)
- `get_daily_weather(location, days=7, units="metric")` - multi-day daily aggregates (1-16 days)
- `get_weather_alerts(location)` - authoritative US NWS active alerts with typed
  `success`/`unavailable`/`unsupported` status and coverage metadata
- `geocode_location(location)` - coordinates, timezone, and `request_id` for a place name

`units` accepts `metric`, `imperial`, or explicit `auto`; `auto` selects imperial for US
locations and metric otherwise. Hourly forecasts are rolling upcoming local hours (not
midnight-sliced); daily records start with today's local provider date. Sunrise/sunset use IANA
timezone rules while daily `date` labels preserve the provider's fixed-offset date. Forecast
tools contain no alert data and never justify "no alerts"; use `get_weather_alerts` for warnings,
severe-weather or safety questions, and briefings that make alert claims. Alert lookups bypass
the geocoding cache, perform up to three uncached upstream requests (fresh geocoding + up to two
NWS calls), and are never cached.

Workflow for a weather request:

1. **Tool Registration**: The service registers its tools with metadata and parameter schemas
2. **Tool Invocation**: When GitHub Copilot calls a tool, the request is processed by FastMCP
3. **Weather Retrieval**: The service:
   - Parses and validates the location input (empty/whitespace/over-100-character locations fail
     with `Invalid location` before provider work)
   - Checks the cache for location coordinates (forecast/geocode tools); alert lookups fetch
     geocoding fresh with `use_cache=False`
   - If not cached (or bypassed), geocodes the location using the Open-Meteo API
   - Retrieves current/hourly or daily data from the Open-Meteo API, or verifies NWS point
     support and retrieves active alerts from api.weather.gov
   - Formats typed responses with units, provenance, timestamps, and correlation IDs
4. **Response**: Typed weather/alert data is returned as MCP `structuredContent` validated against
   the tool's output schema. Failures use the kit's structured error envelope
   (`invalid_arguments`, `tool_error`, or `internal_error`); alert provider failures instead
   return typed `unavailable`/`unsupported` results with null `alerts`.

Caching is transparent to the client and doesn't affect the protocol's stateless nature.

### Framework Integration: FastMCP and mcp-service-kit

**FastMCP:**
- Implements the Model Context Protocol specification in Python
- Handles tool registration, invocation and serialization
- Provides both stdio and HTTP (streamable HTTP) transports

**mcp-service-kit:**
- `BaseService` / `BaseMCPServer` base classes that this project extends
- `create_main_with_modes()` - the standard `--mode stdio|http` CLI
- Pydantic settings classes (`BaseServerConfig`, `RedisCacheConfig`)
- An optional Redis-backed cache that degrades to no caching when Redis is down
- Helpers for loading tool docstrings from `instructions.md` files

Layering:

```
FastMCP (protocol + transports)
  └── mcp-service-kit (BaseMCPServer, CLI, config, cache)
        └── mcp_weather (WeatherMCPServer, WeatherMCPService, tools)
              ├── WeatherService / GeocodingService → Open-Meteo API
              └── WeatherAlertsService → api.weather.gov (NWS)
```

### Integration with GitHub Copilot

When a user asks GitHub Copilot about the weather in a location:

1. Copilot recognizes the intent to retrieve weather information
2. Copilot calls the `get_hourly_weather` tool on the Weather MCP service
3. Weather data is fetched and returned in a structured format
4. Copilot interprets the structured data and presents it to the user in natural language

### VS Code Integration with mcp.json

The repository includes `.vscode/mcp.json` with two entries:

```json
{
    "servers": {
        "weather": {
            "type": "stdio",
            "command": "uv",
            "args": ["run", "mcp-weather"]
        },
        "weather-http": {
            "type": "http",
            "url": "http://localhost:3000/mcp"
        }
    },
    "inputs": []
}
```

1. **stdio (Local Development)** - VS Code launches the server itself; nothing else to run.
2. **HTTP** - connects to a server started with `./run-server.sh` (or `uv run mcp-weather --mode http --no-auth`).

# Weather Service Architecture

## Key Components

1. **Server Layer (`server.py`)**:
   - `WeatherMCPServer` extends `BaseMCPServer` from mcp-service-kit (title, description, version, client instructions)
   - `WeatherMCPService` extends `BaseService`: creates the cache and services, registers the tools
   - `main` is built with `create_main_with_modes()`

2. **Service Layer (`weather_service.py`, `geocoding_service.py`, `weather_alerts_service.py`)**:
   - Business logic for Open-Meteo geocoding/weather and NWS alerts
   - Expected provider/location failures raise `ToolError`; alert provider failures return typed
     `unavailable`/`unsupported` results

3. **Feature Modules (`features/hourly_weather/`, `features/daily_weather/`, `features/weather_alerts/`, `features/geocoding/`)**:
   - `tool.py` - MCP tool registration
   - `models.py` - feature data models
   - `instructions.md` - the tool description shown to the AI

4. **Caching Layer**:
   - Location coordinates are cached; `WEATHER_CACHE_BACKEND` picks `memory` (default), `redis` or `none`
   - The Redis backend (via mcp-service-kit) falls back to no caching if Redis is unavailable

## MCP Tool Implementation

Tools are registered with FastMCP, and their docstrings are loaded from each feature's
`instructions.md`:

```python
@mcp.tool()
@inject_docstring(lambda: load_instruction("instructions.md", __file__))
async def get_hourly_weather(
    location: str,
    hours: Annotated[StrictInt, Field(ge=1, le=48)] = 12,
    units: Literal["metric", "imperial", "auto"] = "metric",
) -> WeatherResponse:
    ...
```

Docstrings become direct instructions for AI assistants: the LLM receives them when deciding
how and when to call a tool, so rich descriptions, parameter documentation and example queries
help it pick the right tool and format requests correctly. Keeping them in `instructions.md`
lets you edit that guidance without touching code.

## Authentication

HTTP transport is served **without authentication**. Protect it at the gateway or network
level (for example with agentgateway / K-Gateway, see [examples/](examples/README.md)).

Because no auth provider is configured, mcp-service-kit refuses HTTP startup unless
`--no-auth` or `MCP_AUTH_ENABLED=false` is set; `./run-server.sh` and the Compose command pass
`--no-auth`. If you need authentication in the server itself, mcp-service-kit lets a server
override `create_auth_provider()` to return a FastMCP auth provider (e.g. `JWTVerifier`); this
project does not override it.

## Running the Service

### Command Line Interface

```bash
# Show help
uv run mcp-weather --help

# stdio transport (default - for MCP clients like Claude Desktop or VS Code)
uv run mcp-weather
uv run mcp-weather --mode stdio

# HTTP transport (MCP endpoint at http://HOST:PORT/mcp; --no-auth is required)
uv run mcp-weather --mode http --host 0.0.0.0 --port 3000 --no-auth

# More logging
uv run mcp-weather --mode http --no-auth --log-level DEBUG
```

**Options:**
- **--mode**: `stdio` (default) or `http`
- **--host**: Host to bind to in HTTP mode (default: 0.0.0.0)
- **--port**: Port to bind to in HTTP mode (default: 3000)
- **--log-level**: DEBUG, INFO (default), WARNING or ERROR
- **--no-auth**: Disable authentication in HTTP mode; required here because no auth provider is configured
- **--tool-discovery**: `eager` (default here) or `dynamic` (progressive `search_tools`/`call_tool`/`get_instructions`)

### Scripts

```bash
# Run the server over HTTP (extra arguments are passed through)
./run-server.sh
./run-server.sh --port 3001 --log-level DEBUG

# Test a running HTTP server with the MCP client
./test-mcp.sh
./test-mcp.sh "Vancouver, Canada"
```

`./test-mcp.sh` runs `tools/test_weather_mcp_client.py`, which lists all four tools and exercises
`get_hourly_weather`, `get_daily_weather`, `get_weather_alerts`, and `geocode_location` (printing
effective units, forecast horizons, and alert status/coverage without treating typed
`unavailable`/`unsupported` as a crash). It connects to `$MCP_URL`
(default `http://localhost:3000/mcp`, or pass `--url`) and sends `$MCP_TOKEN` (or `--token`)
as a Bearer token only if one is given, e.g. when testing through a gateway that requires it:

```bash
uv run python tools/test_weather_mcp_client.py --url http://localhost:3000/mcp "Paris, France"
```

## Project Structure

```
mcp_weather/
├── __init__.py              # Package exports and metadata
├── config.py                # AppConfig (kit server config, cache backend, Open-Meteo/NWS URLs and NWS User-Agent)
├── location_data.py         # LocationData geocoding cache record
├── models.py                # Compatibility re-exports of canonical models
├── weather_service.py       # Weather API client (Open-Meteo)
├── weather_alerts_service.py # NWS point verification and active alerts client
├── geocoding_service.py     # Geocoding API client (Open-Meteo)
├── server.py                # WeatherMCPServer / WeatherMCPService, entry point
├── README.md                # Feature-based architecture documentation
├── features/                # Feature modules
│   ├── __init__.py
│   ├── README.md
│   ├── hourly_weather/      # get_hourly_weather tool
│   │   ├── models.py
│   │   ├── instructions.md
│   │   └── tool.py
│   ├── daily_weather/       # get_daily_weather tool
│   │   ├── models.py
│   │   ├── instructions.md
│   │   └── tool.py
│   ├── weather_alerts/      # get_weather_alerts tool (NWS)
│   │   ├── models.py
│   │   ├── instructions.md
│   │   └── tool.py
│   └── geocoding/           # geocode_location tool
│       ├── models.py
│       ├── instructions.md
│       └── tool.py
└── shared/                  # Shared components
    ├── README.md
    ├── models.py            # Shared models (measurements, wind, coordinates, location request)
    ├── time_utils.py        # UTC clock, IANA validation, RFC 3339/offset-aware formatting
    ├── units.py             # Unit profiles and provider metadata validation
    ├── correlation.py       # Per-call request correlation
    └── http_utils.py        # Bounded 2 MiB provider JSON reader

tools/test_weather_mcp_client.py   # MCP test client (used by test-mcp.sh) covering all four tools
examples/kubernetes/               # Kubernetes deployment examples
```

## Module Dependencies

```
mcp_weather/server.py
├── mcp_service_kit (BaseMCPServer, BaseService, create_main_with_modes; create_redis_store for the Redis backend)
├── config.py (AppConfig, WeatherAPIConfig incl. WEATHER_NWS_* settings)
├── weather_service.py / geocoding_service.py / weather_alerts_service.py (business logic)
├── features/hourly_weather/tool.py
│   ├── weather_service.py
│   └── hourly_weather/models.py
├── features/daily_weather/tool.py
│   ├── weather_service.py
│   └── daily_weather/models.py
├── features/weather_alerts/tool.py
│   ├── weather_alerts_service.py
│   └── weather_alerts/models.py
└── features/geocoding/tool.py
    ├── geocoding_service.py
    └── geocoding/models.py
```

## Separation of Concerns

- **config.py** - typed configuration from environment variables; no business logic
- **models.py** - Pydantic request/response schemas; no business logic
- **weather_service.py / geocoding_service.py / weather_alerts_service.py** - API clients, data transformation, WMO code translation, NWS status classification; no transport concerns
- **features/*/tool.py** - MCP tool registration only
- **server.py** - wires config, cache, services and tools into the mcp-service-kit server

## Key Design Patterns

### Inheritance and Extension
```python
class WeatherMCPServer(BaseMCPServer):
    @property
    def service_title(self) -> str:
        return "Weather MCP Server"
```

### Dependency Injection
```python
# WeatherMCPService.initialize()
cache = self._create_cache()  # memory, redis or none, from WEATHER_CACHE_BACKEND
self.geocoding_service = GeocodingService(self.config.weather_api.geocoding_url, cache)
self.weather_service = WeatherService(self.config.weather_api, cache)
self.alerts_service = WeatherAlertsService(self.config.weather_api, self.geocoding_service)

# WeatherMCPService.register_mcp_tools()
hourly_weather.tool.register_tool(mcp, self.weather_service)
daily_weather.tool.register_tool(mcp, self.weather_service)
weather_alerts.tool.register_tool(mcp, self.alerts_service)
geocoding.tool.register_tool(mcp, self.geocoding_service)
```

## Environment Variables Reference

| Variable | Description | Default |
|----------|-------------|---------|
| `MCP_TRANSPORT` | Transport mode (`stdio`/`http`) | `stdio` |
| `MCP_HOST` | HTTP bind address | `0.0.0.0` |
| `MCP_PORT` | HTTP port | `3000` |
| `MCP_AUTH_ENABLED` | Auth provider switch in HTTP mode; set `false` when no provider is configured | `true` |
| `MCP_TOOL_DISCOVERY` | Tool listing mode: `eager` (this server's default) or `dynamic` | `eager` |
| `WEATHER_CACHE_BACKEND` | Geocoding cache: `memory`, `redis` (needs the `[redis]` extra) or `none` | `memory` |
| `WEATHER_CACHE_MAX_ENTRIES` | Locations kept by the memory backend | `1000` |
| `MCP_REDIS_HOST` | Redis server host (Redis backend only, as are the other `MCP_REDIS_*`) | `localhost` |
| `MCP_REDIS_PORT` | Redis server port | `6379` |
| `MCP_REDIS_DB` | Redis database number | `0` |
| `MCP_REDIS_PASSWORD` | Redis password | (none) |
| `MCP_REDIS_NAMESPACE` | Redis key namespace | `weather` |
| `MCP_REDIS_TTL` | Cache TTL in seconds | `28800` (8 hours) |
| `MCP_REDIS_TIMEOUT` | Timeout per Redis operation, in seconds | `10.0` |
| `WEATHER_GEOCODING_URL` | Open-Meteo geocoding URL | `https://geocoding-api.open-meteo.com/v1/search` |
| `WEATHER_API_URL` | Open-Meteo weather URL | `https://api.open-meteo.com/v1/forecast` |
| `WEATHER_NWS_ALERTS_URL` | NWS active alerts URL | `https://api.weather.gov/alerts/active` |
| `WEATHER_NWS_POINTS_URL` | NWS point metadata URL | `https://api.weather.gov/points` |
| `WEATHER_NWS_USER_AGENT` | NWS User-Agent header (derived from package version by default) | `mcp-weather/0.5.0 (https://github.com/geosp/mcp-weather)` |

CLI arguments (`--host`, `--port`, `--no-auth`, `--tool-discovery`) override the corresponding variables when given.
When the server is started with the `mcp-weather` command, `--mode` (default `stdio`) always
sets the transport, so use `--mode http --no-auth` rather than `MCP_TRANSPORT` there.

## Implementation Features

- **Location Intelligence**: Smart handling of ambiguous locations (e.g., distinguishing "Paris, France" from "Paris, Texas")
- **Weather Code Translation**: Converting numeric weather codes to human-readable descriptions
- **Error Resilience**: Forecasts use Open-Meteo and alerts use NWS; expected failures use structured kit error codes and fixed safe messages, while alert provider failures return typed unavailable/unsupported results with null alerts
- **Caching Strategy**: Only geocoding coordinates are cached; weather data is always fresh, alerts are never cached, and alert lookups bypass the geocoding cache
- **Stateless Design**: Each request is self-contained for horizontal scalability; per-call request IDs correlate logs and responses
