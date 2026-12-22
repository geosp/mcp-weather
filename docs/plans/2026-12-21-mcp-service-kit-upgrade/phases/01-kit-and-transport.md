---
phase: 1
title: Kit upgrade and transport settings
status: impl-reviewed
branch: feat/3-mcp-service-kit-upgrade
base: ed603bb6207b62ba0880bbcfdfc2851c6427f604
delivers: [R1, R2, R3, R4]
design_review: { status: passed, rounds: 2, last: 2026-12-21 }
impl_review: { status: passed, rounds: 1, last: 2026-12-21 }
approved: 2026-12-21
---

# Phase 01 · Kit upgrade and transport settings

## Goal

The project runs on mcp-service-kit v0.4.1 with eager discovery by default; env and CLI overrides
work; HTTP startup requires explicit no-auth; every HTTP launch path passes no-auth, sets discovery
via `MCP_TOOL_DISCOVERY`, and targets `/mcp`.

## Tasks

### 1. Dependency

- [x] 1.1 Update both `mcp-service-kit` pins in `pyproject.toml` to `v0.4.1` (keep the optional
  `redis` extra), relock with uv 0.13.5, and add `tests/test_versions.py` asserting package metadata
  versions (R1, D1, R7). Verify: `uvx --from uv==0.13.5 uv lock --check`, `uv sync --locked`,
  `uv run pytest tests/test_versions.py`.

### 2. Server configuration

- [x] 1.2 Add `WeatherServerConfig(BaseServerConfig)` in `mcp_weather/config.py` with
  `tool_discovery` defaulting to `eager`; use it for `AppConfig.server`; add `tests/test_config.py`
  covering the eager default plus `MCP_TOOL_DISCOVERY=dynamic` and `--tool-discovery dynamic` via
  `apply_cli_args_to_environment` (R2, D2, R7). Verify: `uv run pytest tests/test_config.py`.

- [x] 1.3 Keep `create_main_with_modes` wiring compatible with v0.4.1; add `tests/test_server.py`
  for auth-refusal, `--no-auth`, `MCP_AUTH_ENABLED=false`, endpoint `/mcp`, and the no-auth warning
  (R3, D5, R7). Verify: `uv run pytest tests/test_server.py` and
  `uv run mcp-weather --mode http --port 3999` exits before serving.

### 3. HTTP launch paths

- [x] 1.4 Update `compose.yaml`, `run-server.sh`, both Kubernetes deployment manifests, and
  `.vscode/mcp.json`: pass `--no-auth` to each HTTP command, set `MCP_TOOL_DISCOVERY` env to `eager`
  by default (no `--tool-discovery` CLI flag), use `/mcp` URLs without trailing slash, and keep
  compose's loopback publish default. Add `tests/test_launch_paths.py` asserting these launch-path
  rules (including `.vscode/mcp.json` as URL-only) (R4, D2, D5, R7). Verify:
  `uv run pytest tests/test_launch_paths.py` and `rg` checks show no `/mcp/` or `--tool-discovery`.

## Rollout

None beyond the plan's Rollout & rollback.
