---
title: Upgrade mcp-service-kit to v0.4.1
status: closed
created: 2026-12-21
updated: 2026-12-22
risk: rigorous
triggers: [migration, public-contract, security]
design_review: { status: passed, rounds: 2, last: 2026-12-21 }
approved: 2026-12-21
adr_review: 2026-12-21
---

# Upgrade mcp-service-kit to v0.4.1

## Summary

Move the weather MCP server from mcp-service-kit v0.1.0 to v0.4.1. The kit refuses auth-less HTTP
unless `--no-auth` or `MCP_AUTH_ENABLED=false` is set, defaults to dynamic tool
discovery, validates typed tool outputs, and wraps failures in structured error codes. The server
keeps its two tools, defaults to eager discovery, returns typed models with unchanged JSON field
names, and passes explicit no-auth and `/mcp` through every HTTP path. Risks are a missed launch
path, tests reaching Open-Meteo, errors under the wrong code, FastMCP drift, and stale docs; tests
and a recorded clean-checkout smoke check cover them. The release also bumps the project to 0.4.0,
corrects `QUICKSTART.md` to the existing Unlicense, and updates docs and the client script. Issue #3
tracks the work.

## Why

The project pins mcp-service-kit v0.1.0, which predates tool contracts, output validation,
structured errors, and the discovery interface. v0.4.1 is the latest tag; it adds those guarantees
and caps FastMCP at `>=4.1.3,<4.3`.

## What changes

- Pin mcp-service-kit at v0.4.1 and relock FastMCP into the kit's range.
- Default discovery to eager with `MCP_TOOL_DISCOVERY=dynamic` / `--tool-discovery dynamic` opt-in.
- Require `--no-auth` or `MCP_AUTH_ENABLED=false` on every HTTP launch path.
- Return typed `WeatherResponse` and `GeocodingResponse` models and map failures to kit error codes.
- Consolidate duplicate models, add offline tests, update docs/client/deployments, bump to 0.4.0.

### Non-goals

- Adding a server-side auth provider or identity integration; gateway or network protects HTTP (D5).
- New weather/geocoding features, response caching middleware, or Redis protocol changes.
- Publishing a package or creating the release tag; the owner does that in rollout.

## Terms

- **eager discovery**: kit mode where `tools/list` advertises both tools directly.
- **dynamic discovery**: kit mode where clients see `search_tools`, `call_tool`, and optionally
  `get_instructions`.
- **outputSchema**: JSON Schema FastMCP advertises for a typed tool's result; kit 0.4.1 validates
  the returned `structuredContent` against it.
- **structured error envelope**: a wire result with `isError: true` and
  `structuredContent.error` holding `code`, `message`, and optional `details`.
- **`/mcp` endpoint**: FastMCP's default streamable HTTP path used by kit 0.4.1; the server sets no
  custom path.
- **HTTP launch path**: `compose.yaml`, `run-server.sh`, the two Kubernetes deployment manifests,
  and `.vscode/mcp.json` (URL only).
- **gateway protection**: the deployment assumption that HTTP is bound to loopback (compose
  defaults to `127.0.0.1`) or behind the cluster gateway; the repository adds no auth provider.
- **`ci-ok`**: the required GitHub check aggregating workflow jobs; the ruleset blocks merges until
  it passes.
- **`MCP_WEATHER_VERSION`**: compose selector for the code revision; unset runs the checkout, and
  pre-v0.4.0 tags lack the new kit contract.
- **cache paths**: `WeatherMCPService._create_cache()` backends configured by `WEATHER_CACHE_BACKEND`
  (`memory` uses `MemoryStore`, `none` uses `NullStore`); cache tests guard current serialization
  while models consolidate.
- **kit error normalization**: kit 0.4.1's outermost middleware turns uncaught handler exceptions
  and framework errors into the structured error envelope; schema mismatches use
  `output_validation_failed`.
- **`ToolError`**: FastMCP exception that kit maps to `tool_error` when raised without a
  `__cause__` (with `from None`); request-model validation and provider failures use it.
- **`AppConfig` / `BaseServerConfig`**: `AppConfig` is the pydantic app config in
  `mcp_weather/config.py`; its `server` field is a kit `BaseServerConfig` holding `transport`,
  `auth_enabled`, and `tool_discovery`.
- **model roles**: `LocationData` is the geocoding result/cache record; `WeatherResponse` is the
  weather tool result; `GeocodingResponse` is the geocode tool result; `LocationRequest` is the
  shared validated location base for `WeatherRequest` (weather) and `GeocodingRequest` (geocode).
- **launch docs**: `README.md`, `QUICKSTART.md`, `examples/README.md`, feature `instructions.md`
  files, `tools/test_weather_mcp_client.py`, `test-mcp.sh`, `setup-dev.sh`, module docstrings in
  `mcp_weather/server.py` and `mcp_weather/__init__.py`, and Kubernetes READMEs.

## Requirements

### R1 · Kit and FastMCP resolve to supported versions

The project depends on v0.4.1 and a FastMCP version the kit supports.
- **Given** a clean checkout with uv 0.13.5, **when** `uv lock --check` and `uv sync --locked` run, **then** they pass and package metadata reports mcp-service-kit 0.4.1 and FastMCP in `>=4.1.3,<4.3`.
- **Given** `pyproject.toml`, **when** both mcp-service-kit references are inspected, **then** both pin v0.4.1 and the optional `redis` extra remains.

### R2 · Eager discovery is the default with an override

The server defaults to eager discovery and lets operators switch to dynamic via env or CLI.
- **Given** no `MCP_TOOL_DISCOVERY` value or CLI flag, **when** `AppConfig` is built, **then** `server.tool_discovery` is `eager`.
- **Given** `MCP_TOOL_DISCOVERY=dynamic`, **when** `AppConfig` is built, **then** `server.tool_discovery` is `dynamic`.
- **Given** CLI arguments `--tool-discovery dynamic` parsed by the kit parser and applied, **when** `AppConfig` is built, **then** `server.tool_discovery` is `dynamic`.
- **Given** an eager-mode server, **when** a client lists tools, **then** `get_hourly_weather` and `geocode_location` are listed and `search_tools` and `call_tool` are absent.

### R3 · HTTP startup requires explicit no-auth

An HTTP server with no auth provider starts only when authentication is explicitly disabled.
- **Given** `transport=http` and `auth_enabled=true`, **when** the app is created without disabling auth, **then** startup raises the kit auth configuration error before serving.
- **Given** `transport=http` and the `--no-auth` CLI flag applied, **when** the app is created, **then** it succeeds, `http_endpoint_url()` ends with `/mcp`, and the kit's no-auth warning is logged.
- **Given** `transport=http` and `MCP_AUTH_ENABLED=false`, **when** the app is created, **then** it succeeds and serves the same `/mcp` endpoint.

### R4 · Every HTTP launch path targets no-auth and /mcp

Each repository HTTP launch path carries the required transport flags and `/mcp` endpoint.
- **Given** `compose.yaml`, `run-server.sh`, and both Kubernetes deployment manifests, **when** inspected, **then** each passes `--no-auth` and does not pass `--tool-discovery` on the command line, so environment and CLI overrides remain effective.
- **Given** `compose.yaml` and the Kubernetes deployment manifests, **when** inspected, **then** discovery is set through `MCP_TOOL_DISCOVERY` env with an `eager` default (operators switch to `dynamic` there).
- **Given** those paths and `.vscode/mcp.json`, **when** URLs are inspected, **then** each client URL ends in `/mcp` with no trailing slash; compose documents host port 3001, local runs 3000.
- **Given** `compose.yaml`, `run-server.sh`, Kubernetes manifests, and `.vscode/mcp.json`, **when** searched for `/mcp/` in those paths, **then** no stale trailing-slash URL remains, and compose keeps its loopback publish default.

### R5 · Typed tool outputs validate against their schemas

Both tools return typed models whose wire results pass output validation.
- **Given** a successful `get_hourly_weather` call, **when** called through a wire MCP client in eager and dynamic mode, **then** `isError` is false and `structuredContent` validates against the tool's `outputSchema` with fields `location`, `country`, `coordinates`, `timezone`, `current_conditions`, `hourly_forecast`, and `data_source`.
- **Given** a successful `geocode_location` call, **when** called in eager and dynamic mode, **then** `isError` is false and `structuredContent` validates with fields `location`, `country`, `coordinates` (`latitude`, `longitude`), and `timezone`.
- **Given** service results, **when** handlers return them, **then** `get_hourly_weather` returns the canonical `WeatherResponse` and `geocode_location` maps `LocationData` into canonical `GeocodingResponse` (with `Coordinates`), both returned directly without `model_dump()`.

### R6 · Failures use structured codes and safe messages

Failures carry kit structured codes and fixed safe messages. FastMCP input validation emits
`invalid_arguments`; request-model and provider failures use `ToolError`; uncaught exceptions rely
on kit normalization and become `internal_error`.
- **Given** a wire call missing `location` or passing a non-string, **when** the tool is called, **then** `isError` is true and `structuredContent.error.code == "invalid_arguments"` (FastMCP input validation).
- **Given** a call to either tool with an empty, whitespace-only, or over-100-character location, **when** the request model is validated in the handler, **then** `isError` is true, `error.code` is `tool_error`, and the message is the fixed safe text `"Invalid location"` with no raw input.
- **Given** a geocoder miss, **when** `geocode_location` is called, **then** `isError` is true, `error.code` is `tool_error`, and the message is `"Location not found"`.
- **Given** an upstream Open-Meteo failure, **when** either tool is called, **then** `isError` is true, `error.code` is `tool_error`, and the message is `"Geocoding service unavailable"` or `"Weather service unavailable"` with no upstream response body.
- **Given** an unexpected handler exception, **when** the wire call fails, **then** `isError` is true, `error.code` is `internal_error`, and the message is the kit's generic bounded text with no exception text or traceback.
- **Given** a malformed upstream Open-Meteo payload that fails record or response validation, **when** either tool is called, **then** `isError` is true and `error.code` is `internal_error` (the unexpected-error path in D4).

### R7 · New behavior is covered by offline deterministic tests

The suite runs offline and covers every guaranteed behavior, plus cache compatibility while models
consolidate.
- **Given** the test suite, **when** it runs with an outbound HTTP guard, **then** every test passes and no outbound connection is attempted.
- **Given** the upgraded behavior, **when** the suite runs, **then** it covers package versions (R1), config defaults and CLI/env overrides (R2), HTTP auth refusal/no-auth/env disabling (R3), launch-path flags/URLs/env (R4), typed outputs and field names (R5), error codes (R6), and memory/none cache paths.
- **Given** a clean checkout, **when** the phase 03 manual smoke check runs, **then** HTTP startup refuses without `--no-auth`, starts with `--no-auth` at `/mcp`, and the client script reaches it.

### R8 · Docs and client tools match the upgraded interface

Launch docs, the test client, and license wording match the upgraded interface.
- **Given** launch docs and example files, **when** inspected, **then** they document `/mcp`, `--no-auth`/`MCP_AUTH_ENABLED`, eager default and dynamic opt-in, typed output models, and structured errors.
- **Given** `tools/test_weather_mcp_client.py` and `test-mcp.sh`, **when** inspected, **then** the client reads `structuredContent`, surfaces structured error codes, defaults to `http://localhost:3000/mcp`, and its help matches.
- **Given** `QUICKSTART.md`, **when** the license section is read, **then** it states the existing Unlicense (a documentation correction; no license change).
- **Given** launch docs and examples, **when** searched for trailing-slash `/mcp/` URLs or stale MIT/Dictionary return wording, **then** no stale match remains.

## Decisions

### D1 · Pin mcp-service-kit at the v0.4.1 tag

Depend on v0.4.1 in both references and keep the optional redis extra. Rejected: staying on
v0.1.0 (lacks the contract) and tracking `main` (unreproducible).
Details: notes.md#d1

### D2 · Default to eager discovery through a config subclass

Add `WeatherServerConfig(BaseServerConfig)` with `tool_discovery: "eager"` default and use it for
`AppConfig.server`, so env and CLI override it. Launch paths pass no `--tool-discovery` flag; they
set `MCP_TOOL_DISCOVERY` env when a default is shown, leaving env/CLI overrides effective.
Rejected: changing the kit (release-bound), flags only in launch paths (bare CLI stays dynamic and
env override is lost), dynamic default (extra round trip; hides per-tool client policies).
Details: notes.md#d2

### D3 · One canonical model set per feature with compatibility re-exports

Shared components (`Measurement`, `WindData`, `Coordinates`, `LocationInfo`, and the validated
`LocationRequest` base) live in `shared/models.py`. `features/hourly_weather/models.py` owns
`WeatherRequest`, `ForecastRequest`, `CurrentConditions`, `HourlyForecast`, `WeatherResponse`;
`features/geocoding/models.py` owns `GeocodingRequest` (validated like `WeatherRequest`) and
`GeocodingResponse` (with `Coordinates`). `mcp_weather/models.py` keeps `LocationData` and
re-exports every previously public model name so existing imports keep working. Rejected: keeping
duplicates (mypy mismatch). Details: notes.md#d3

### D4 · Return typed models and control error causes

Handlers validate request models and catch `pydantic.ValidationError` (not FastMCP's
`ValidationError`), then raise `ToolError` with fixed messages and `from None` (`__cause__` is
`None`). Provider services raise `ToolError` with fixed messages and `from None` for `ClientError`
and timeout failures (`TimeoutError`, including aiohttp timeout subclasses), non-200 responses, and
not-found results, while unexpected exceptions (including malformed provider records) propagate to
kit normalization for `internal_error`. FastMCP signature validation produces `invalid_arguments`.
Fixed messages: `"Invalid location"`, `"Location not found"`, `"Geocoding service unavailable"`,
`"Weather service unavailable"`; every provider failure branch uses its service-unavailable
message. Rejected: dict outputs (no validation) and `raise ... from` causes (kit maps them to
`internal_error`). Details: notes.md#d4

### D5 · ### D5 · Keep HTTP auth-less behind the gateway

The server defines no auth provider; every HTTP launch path passes `--no-auth`, while
`MCP_AUTH_ENABLED=false` also works for env-driven runs and is tested; `BaseServerConfig` keeps
`auth_enabled=True` so a missing flag fails fast. Gateway protection is an operator assumption:
compose keeps its `127.0.0.1` publish default, Kubernetes examples sit behind the cluster gateway,
and the phase 03 smoke check binds to localhost. Rejected: defaulting auth off (silently exposes
HTTP) and adding JWT/Authentik (out of scope; gateway handles identity). Details: notes.md#d5

### D6 · ### D6 · Offline tool tests through the in-process FastMCP client

Build test apps with `WeatherMCPServer.create_mcp_app()` so kit middleware (output validation,
discovery, error normalization) runs; monkeypatch service methods for wire contract tests, and add
provider-level tests with a fake aiohttp session/response for upstream branches. The outbound guard
patches the imported `ClientSession` bindings in `weather_service.py`, `geocoding_service.py`, and
`features/geocoding/tool.py` to block only outbound request methods (session construction/context
stays allowed) and includes a self-test; add `pytest-asyncio` to the dev dependency group and
`asyncio_mode = "auto"`. Rejected: live Open-Meteo calls (flaky), bare FastMCP servers (no kit
middleware), external mock server (extra moving parts). Details: notes.md#d6

### D7 · Bump version to 0.4.0 and correct the license statement

Set `[project].version` to 0.4.0, update release examples, and correct `QUICKSTART.md`'s MIT
wording to the existing Unlicense (no license change). Rejected: leaving 0.3.0 (release out of
sync with the kit upgrade). The tag and publish stay owner-only.

## Assumptions

- Clients tolerate added `structuredContent` and rely only on existing JSON field names.
- `mcp_weather.models` keeps importing every previously public model name; internal imports may
  point at the canonical shared/feature modules.
- The gateway or network protects HTTP outside this repo: compose keeps loopback publishing and
  Kubernetes examples stay behind the cluster gateway; the repo verifies neither deployment.
- The in-process FastMCP client in the locked version can exercise eager and dynamic modes without
  opening a port.
- Open-Meteo may be unreachable from the manual check; the record states so rather than treating it
  as a code failure.

## Risks

- A launch path misses `--no-auth` or the discovery env → updated in phase 01; R3/R4/R7 tests and
  the recorded phase 03 smoke check cover refusal, env overrides, and startup.
- Kit error classification turns `ToolError` with a cause into `internal_error` → R6 tests assert
  exact codes; D4 and notes d4 state the cause rule, including provider `from e` removal.
- FastMCP drifts outside `>=4.1.3,<4.3` → R1 metadata test and clean-checkout `uv lock --check`.
- A test reaches the network → monkeypatched services plus a guard patching imported bindings and
  a guard self-test.
- Docs/examples keep stale `/mcp/`, MIT, or Dictionary wording → R4/R8 stale-pattern checks and
  the expanded launch-docs list are updated in phase 03.

## Rollout & rollback

All three phases reach `master` through PR #4 (`feat/3-mcp-service-kit-upgrade`), behind `ci-ok`.
Phases 02 and 03 were stacked into that branch through PR #5 (into phase 01's branch) and PR #6
(into phase 02's branch); they were not separate merges to `master`. During the pre-tag window,
compose with `MCP_WEATHER_VERSION` unset runs the checkout, and the Kubernetes manifests run
`uvx --from git+https://github.com/geosp/mcp-weather` from the default branch (their image tag is
the runner image `ghcr.io/geosp/mcp-weather:master`). Do not set `MCP_WEATHER_VERSION` to a
pre-v0.4.0 tag. Once PR #4 merges, the owner tags `v0.4.0` and lets the existing Docker workflow
publish; the `v0.4.0` tag and image do not exist until that tag and publish complete. PR #4 already
updates release examples/comments in docs and compose to `v0.4.0` (the Kubernetes manifests stay on
the default branch); operators pin deployment image/tag references if they choose to. No cache migration is required: the geocoding cache dict shape is
unchanged and no response-caching middleware is added. Rollback: revert PR #4's merge commit with a
PR behind `ci-ok`, and redeploy the previous `MCP_WEATHER_VERSION`/image/tag references an operator
had set.

## Open questions

- None

## Impact

- Packages / directories: `mcp_weather/`, `tests/`, `tools/`, `docs/plans/`, `docs/demos/`,
  `docs/reviews/`, `examples/`, `.vscode/`, `compose.yaml`, `run-server.sh`, `README.md`,
  `QUICKSTART.md`, `AGENTS.md`, `pyproject.toml`, `uv.lock`.
- Data: geocoding cache entries (existing dict format, no migration); MCP tool results gain
  `structuredContent` and typed schemas.
- Jobs / APIs: MCP tools `get_hourly_weather` and `geocode_location`; HTTP endpoint `/mcp`;
  GitHub `ci-ok` checks; no background jobs.

## Links

- [Issue #3](https://github.com/geosp/mcp-weather/issues/3) — upgrade mcp-service-kit to v0.4.1.
- [mcp-service-kit v0.4.1 README](https://github.com/geosp/mcp-service-kit/blob/v0.4.1/README.md) — kit upgrade notes and contracts.
- [notes.md](notes.md) — evidence, mechanics, import layout, and error-cause detail behind the decisions.
- [docs/reviews/README.md](../../reviews/README.md) — review rules and manual check format.

## Phases

| Phase | Title | Status | Tasks |
| --- | --- | --- | --- |
| 01 | Kit upgrade and transport settings | done | 4/4 |
| 02 | Typed tool contracts and error envelopes | done | 5/5 |
| 03 | Tests, docs, and release readiness | done | 5/5 |

## Decision log

- 2026-12-22 — External review correction: validate complete `LocationData` records before cache reads/writes, classify provider `TimeoutError` with `ClientError` as fixed `tool_error` service-unavailable, keep malformed provider payloads as unexpected `internal_error`, consolidate redundant contract tests, and align rollout with delivery through PR #4.
