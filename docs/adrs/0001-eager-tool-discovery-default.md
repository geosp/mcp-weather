---
status: accepted
date: 2026-12-21
supersedes: null
plan: docs/plans/2026-12-21-mcp-service-kit-upgrade
---

# ADR-0001: Default to eager tool discovery for the two-tool catalog

## Context

mcp-service-kit v0.4.1 defaults to dynamic discovery (`search_tools` and `call_tool`), which adds
a search step and hides per-tool descriptions and annotations from clients until they discover a
tool. This server exposes only `get_hourly_weather` and `geocode_location`, so dynamic discovery
adds a round trip without reducing catalog size. Launch-path flags would break environment
overrides if hardcoded, while leaving the kit default would make bare `mcp-weather` invocations
dynamic. We chose a config subclass default over changing the kit or hardcoding flags.

## Decision

We will default `WeatherServerConfig.tool_discovery` to `eager` in `mcp_weather/config.py` and
leave `MCP_TOOL_DISCOVERY` / `--tool-discovery dynamic` as the opt-in override.

## Consequences

- Clients see both tools immediately with their descriptions, annotations, and client-side policies.
- A future server with a large catalog should reconsider dynamic discovery or per-server defaults.
- Launch paths must not hardcode `--tool-discovery eager`, or operators lose the environment override.
