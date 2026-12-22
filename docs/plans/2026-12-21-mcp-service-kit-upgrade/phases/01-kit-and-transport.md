---
phase: 1
title: Kit upgrade and transport settings
status: draft
branch: null
base: null
delivers: [R1, R2, R3, R4]
design_review: { status: none, rounds: 0, last: null }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 01 · Kit upgrade and transport settings

## Goal

The project runs on mcp-service-kit v0.4.1 with eager discovery by default; CLI/env overrides work;
HTTP startup requires explicit no-auth; every HTTP launch path passes --no-auth, sets discovery via
MCP_TOOL_DISCOVERY, and targets `/mcp`.

## Tasks

### 1. Dependency

- [ ] 1.1 Update both `mcp-service-kit` pins in `pyproject.toml` to `v0.4.1` (keep optional `redis`
  extra), relock with uv 0.13.5, and add `tests/test_versions.py` asserting kit 0.4.1 and FastMCP in
  `>=4.1.3,<4.3` (R1, D1, R7). Verify: `uvx --from uv==0.13.5 uv lock --check`,
  `uv sync --locked`, `uv run pytest tests/test_versions.py`.

### 2. Server configuration

- [ ] 1.2 Add `WeatherServerConfig(BaseServerConfig)` in `mcp_weather/config.py` with
  `tool_discovery` defaulting to `eager`; use it for `AppConfig.server` and add
  `tests/test_config.py` covering default + `MCP_TOOL_DISCOVERY=dynamic` + `--tool-discovery dynamic`
  via `apply_cli_args_to_environment` (R2, D2, R7). Verify: `uv run pytest tests/test_config.py`.

- [ ] 1.3 Keep `create_main_with_modes` wiring compatible with v0.4.1 and add
  `tests/test_server.py`: auth-enabled HTTP app creation raises the kit error; `--no-auth` via
  parser/apply and `MCP_AUTH_ENABLED=false` both create apps; `http_endpoint_url()` ends in `/mcp`;
  the no-auth warning is logged (R3, D5, R7). Verify: `uv run pytest tests/test_server.py` and
  `uv run mcp-weather --mode http --port 3999` exits before serving.

### 3. HTTP launch paths

- [ ] 1.4 Update `compose.yaml`, `run-server.sh`, `examples/kubernetes/manifests/mcp-dynamic/02-deployment.yaml`,
  and `examples/kubernetes/weather-mcp-mcp.yml`: pass `--no-auth` to each HTTP command; set
  `MCP_TOOL_DISCOVERY` env with `eager` default (no `--tool-discovery` CLI flag); update URLs/comments
  to `/mcp` (compose host port 3001, local 3000); update embedded VS Code config; keep compose's
  loopback publish default (R4, D2, D5, R8). Verify with `rg`: every launch path has `--no-auth`, no
  `/mcp/`, no `--tool-discovery`; `MCP_TOOL_DISCOVERY` env appears in compose and K8s manifests.

## Rollout

None beyond the plan's Rollout & rollback.
