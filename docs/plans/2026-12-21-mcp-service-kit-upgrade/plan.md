---
title: Upgrade mcp-service-kit to v0.4.1
status: draft
created: 2026-12-21
updated: 2026-12-21
risk: rigorous
triggers: [migration, public-contract, security]
design_review: { status: none, rounds: 0, last: null }
approved: null
adr_review: null
---

# Upgrade mcp-service-kit to v0.4.1

## Summary

Move the weather MCP server from mcp-service-kit v0.1.0 to v0.4.1. The new kit refuses
auth-less HTTP unless `--no-auth` is passed, defaults to progressive tool discovery, validates
typed tool outputs, and wraps framework failures in structured error codes. The server keeps its
two tools, defaults to eager discovery for that small catalog, returns typed Pydantic models with
unchanged JSON field names, and pins every HTTP launch path to `--no-auth` and `/mcp`. The main
risks are a missed launch path refusing to start, tests accidentally reaching Open-Meteo, and an
error mapped to the wrong code; typed tests and a clean-checkout smoke check cover each.

## Why

The project pins mcp-service-kit v0.1.0, which predates the kit's tool contracts, output
validation, structured errors, and discovery interface. The kit's v0.4.1 release is the current
tag and caps FastMCP at `>=4.1.3,<4.3`; staying on v0.1.0 leaves the server without the guarantees
clients and tests can rely on. Issue #3 tracks the upgrade.

## What changes

- Pin mcp-service-kit at v0.4.1 and relock; remove duplicate response models.
- Default the server to eager tool discovery while allowing `MCP_TOOL_DISCOVERY=dynamic`.
- Require `--no-auth` or `MCP_AUTH_ENABLED=false` on every HTTP launch path.
- Return `WeatherResponse` and `GeocodingResponse` from the tools and map failures to kit error
  codes.
- Update deployment files, tests, docs, and the project version to 0.4.0.

### Non-goals

- Adding a server-side auth provider or identity integration; the gateway or network protects
  HTTP (D5).
- New weather or geocoding features, response caching middleware, or Redis protocol changes.
- Publishing a PyPI package or creating the release tag; the owner does that in rollout.

## Terms

- **eager discovery**: kit mode where `tools/list` advertises the server's tools directly.
- **dynamic discovery**: kit mode where clients see `search_tools`, `call_tool`, and, when
  detailed instructions exist, `get_instructions`.
- **outputSchema**: the JSON Schema FastMCP advertises for a typed tool's result; kit 0.4.1
  validates the returned `structuredContent` against it.
- **structured error envelope**: a wire tool result with `isError: true` and
  `structuredContent.error` carrying `code`, `message`, and optional `details`.
- **HTTP launch path**: `compose.yaml`, `run-server.sh`, the Kubernetes deployment manifests, and
  `.vscode/mcp.json`.
- **launch docs**: `README.md`, `QUICKSTART.md`, feature `instructions.md` files, and
  `tools/test_weather_mcp_client.py` with `test-mcp.sh`.

## Requirements

### R1 · Kit and FastMCP resolve to supported versions

The project depends on mcp-service-kit v0.4.1 and a FastMCP version the kit supports.
- **Given** a clean checkout with uv 0.13.5, **when** `uv lock --check` and `uv sync --locked` run, **then** mcp-service-kit resolves to v0.4.1 and fastmcp satisfies `>=4.1.3,<4.3`.
- **Given** `pyproject.toml`, **when** both mcp-service-kit references are inspected, **then** both pin v0.4.1 and the optional `redis` extra remains.

### R2 · Eager discovery is the default with an override

The server advertises both tools directly unless the operator selects dynamic discovery.
- **Given** no `MCP_TOOL_DISCOVERY` value or CLI flag, **when** `AppConfig` is built, **then** `server.tool_discovery` is `eager`.
- **Given** `MCP_TOOL_DISCOVERY=dynamic` or `--tool-discovery dynamic`, **when** config is built after CLI arguments are applied, **then** `server.tool_discovery` is `dynamic`.
- **Given** an eager-mode server, **when** a client lists tools, **then** `get_hourly_weather` and `geocode_location` are listed and `search_tools` and `call_tool` are absent.

### R3 · HTTP startup requires explicit no-auth

An HTTP server with no auth provider refuses to start unless authentication is explicitly disabled.
- **Given** `transport=http` and `auth_enabled=true`, **when** the app is created without `--no-auth` or `MCP_AUTH_ENABLED=false`, **then** startup fails with the kit's auth configuration error before serving.
- **Given** `transport=http` and `--no-auth`, **when** the server starts, **then** it serves MCP at `/mcp` and logs the no-auth warning.

### R4 · Every HTTP launch path targets no-auth and /mcp

Each HTTP launch path in the repository passes the transport flags and points at `/mcp`.
- **Given** `compose.yaml`, `run-server.sh`, both Kubernetes manifests, and `.vscode/mcp.json`, **when** inspected, **then** each passes `--no-auth` (or `MCP_AUTH_ENABLED=false`), requests eager discovery, and uses a URL ending in `/mcp` with no trailing slash.

### R5 · Typed tool outputs validate against their schemas

Both tools return typed models whose wire results pass the kit's output validation.
- **Given** a successful `get_hourly_weather` call, **when** called through a wire MCP client in eager and dynamic mode, **then** `isError` is false and `structuredContent` validates against the tool's advertised `outputSchema` with fields `location`, `country`, `coordinates`, `timezone`, `current_conditions`, `hourly_forecast`, and `data_source`.
- **Given** a successful `geocode_location` call, **when** called through a wire MCP client in eager and dynamic mode, **then** `isError` is false and `structuredContent` validates against the tool's `outputSchema` with fields `location`, `country`, `coordinates` (`latitude`, `longitude`), and `timezone`.
- **Given** weather and geocoding service results, **when** tool handlers return them, **then** they are instances of the canonical feature models and are returned directly, not through `model_dump()`.

### R6 · Failures use structured codes and safe messages

Tool failures carry the kit envelope and never leak internal text.
- **Given** a wire call missing `location` or passing a non-string, **when** the tool is called, **then** `isError` is true and `structuredContent.error.code` is `invalid_arguments`.
- **Given** an empty, whitespace-only, or over-100-character location, a location the geocoder cannot find, or an upstream Open-Meteo failure, **when** the tool is called, **then** `isError` is true, `structuredContent.error.code` is `tool_error`, and the message contains neither the raw input nor upstream response text.
- **Given** an unexpected exception in a handler, **when** the wire call fails, **then** `isError` is true, `structuredContent.error.code` is `internal_error`, and the message is the kit's generic bounded text with no exception text or traceback.

### R7 · New behavior is covered by offline deterministic tests

The suite runs without outbound network access and pins the upgraded behavior.
- **Given** the test suite, **when** it runs with an outbound HTTP guard installed, **then** every test passes and no outbound connection is attempted.
- **Given** the upgraded behavior, **when** the suite runs, **then** it covers R1 resolution, R2 config and eager/dynamic listing, R3 HTTP auth refusal and no-auth success, R5 typed outputs, R6 error codes, and memory/none cache paths.

### R8 · Docs and client tools match the upgraded interface

Operators and the repository's client script see the new endpoint, auth, discovery, and error
contract.
- **Given** `README.md`, `QUICKSTART.md`, the feature `instructions.md` files, `tools/test_weather_mcp_client.py`, and `test-mcp.sh`, **when** inspected, **then** they document `/mcp`, `--no-auth` or `MCP_AUTH_ENABLED`, eager default and dynamic opt-in, typed output models, and structured errors; the client reads `structuredContent` and defaults to `http://localhost:3000/mcp`; `QUICKSTART.md` states the Unlicense.

## Decisions

### D1 · Pin mcp-service-kit at the v0.4.1 tag

Depend on the current v0.4.1 tag in both dependency references and keep the optional redis extra.
Rejected: staying on v0.1.0 (lacks the contract) and tracking `main` (unreproducible builds).
Details: notes.md#d1

### D2 · Default to eager discovery through a config subclass

Add `WeatherServerConfig(BaseServerConfig)` with a `tool_discovery` default of `eager` and use it
for `AppConfig.server`, so env and CLI still override it. Rejected: changing the kit
(release-bound), passing flags only in launch paths (bare `mcp-weather --mode http` stays
dynamic), and keeping dynamic default (extra search round trip for two tools; per-tool client
policies become invisible). Details: notes.md#d2

### D3 · Keep one canonical model module per feature

Components live in `shared/models.py`; each feature owns its request/response models;
`mcp_weather/models.py` keeps `LocationData` and re-exports `WeatherResponse` for compatibility
instead of defining duplicate classes. Rejected: keeping duplicate classes (they already differ
and broke mypy). Details: notes.md#d3

### D4 · Return typed models and keep error causes explicit

Tools return the canonical models directly; invalid request input raises a `ToolError` with a
fixed safe message and no explicit `__cause__`, so kit 0.4.1 classifies it as `tool_error`.
Rejected: returning dicts (no schema validation) and `raise ... from` validation errors (the
kit would classify them as `internal_error`). Details: notes.md#d4

### D5 · Keep HTTP auth-less behind the gateway

The server defines no auth provider; every HTTP launch path passes `--no-auth` or sets
`MCP_AUTH_ENABLED=false`, while `BaseServerConfig` keeps `auth_enabled=true` so a missing flag
fails fast. Rejected: defaulting auth off (silently exposes HTTP) and adding JWT/Authentik
(out of scope; gateway handles identity). Details: notes.md#d5

### D6 · Offline tool tests through the in-process FastMCP client

Use the FastMCP in-process client with monkeypatched service methods and an outbound HTTP guard;
add `pytest-asyncio` to the dev dependency group and `asyncio_mode = "auto"`. Rejected: live
Open-Meteo calls (flaky, offline CI) and a shared external mock HTTP server (extra moving parts).
Details: notes.md#d6

### D7 · Bump the project version to 0.4.0

Set `[project].version` to 0.4.0 and update release example references. Rejected: leaving 0.3.0
(the release would not reflect the kit upgrade). The tag and publish stay owner-only.

## Assumptions

- Clients tolerate added `structuredContent` and only rely on the existing JSON field names.
- No external consumer imports the removed duplicate classes except through
  `mcp_weather.models`; the compatibility re-exports cover the package's public imports.
- FastMCP's in-process client is available in the locked FastMCP version and can exercise both
  discovery modes without opening a port.
- Open-Meteo may be unreachable from the manual check; the recorded observation says so instead
  of treating it as a code failure.

## Risks

- A launch path missing `--no-auth` fails at deployment → all launch paths are updated in phase
  01 and the startup refusal/acceptance is tested.
- Kit error classification turns a `ToolError` with a cause into `internal_error` → R6 tests
  assert exact codes; D4 documents the cause rule.
- FastMCP resolution drifts outside `>=4.1.3,<4.3` → relock with uv 0.13.5 and assert versions
  in R1 tests.
- A test reaches the network and becomes flaky → monkeypatched services plus an outbound HTTP
  guard in R7.
- Docs and examples keep stale `/mcp/`, MIT, or Dictionary wording → R8 inspection in phase 03.

## Rollout & rollback

Merge phase PRs in order. After the last phase merges, the owner tags `v0.4.0` and lets the
existing Docker workflow publish the image; update `MCP_WEATHER_VERSION` or Kubernetes image
references only after the tag exists. There is no cache migration: the geocoding cache dict shape
is unchanged and no response-caching middleware is added. Rollback reverts the upgrade merge
commits together, including the `--tool-discovery` arguments, because v0.1.0 does not accept that
flag.

## Open questions

- None

## Impact

- Packages / directories: `mcp_weather/`, `tests/`, `tools/`, `docs/plans/`, `docs/demos/`,
  `docs/reviews/`, `examples/kubernetes/`, `.vscode/`, `compose.yaml`, `run-server.sh`,
  `README.md`, `QUICKSTART.md`, `pyproject.toml`, `uv.lock`.
- Data: geocoding cache entries (existing dict format, no migration); MCP tool results gain
  `structuredContent` and typed schemas.
- Jobs / APIs: MCP tools `get_hourly_weather` and `geocode_location`; HTTP endpoint `/mcp`;
  GitHub `ci-ok` checks; no background jobs.

## Links

- [Issue #3](https://github.com/geosp/mcp-weather/issues/3) — upgrade mcp-service-kit to v0.4.1.
- [mcp-service-kit v0.4.1 README](https://github.com/geosp/mcp-service-kit/blob/v0.4.1/README.md) — kit upgrade notes and contracts.
- [docs/reviews/README.md](../../reviews/README.md) — project review rules and manual check format.

## Phases

| Phase | Title | Status | Tasks |
| --- | --- | --- | --- |
| 01 | Kit upgrade and transport settings | draft | 0/4 |
| 02 | Typed tool contracts and error envelopes | draft | 0/4 |
| 03 | Tests, docs, and release readiness | draft | 0/5 |

## Decision log

<!-- One dated line per change made after approval: YYYY-MM-DD · D1 changed: <what and why>. -->
