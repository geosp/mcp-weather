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

The project runs on mcp-service-kit v0.4.1 with eager discovery by default and every HTTP launch
path passing explicit no-auth and using `/mcp`.

## Tasks

### 1. Dependency

- [ ] 1.1 Update both `mcp-service-kit` pins in `pyproject.toml` to `v0.4.1`, keeping the optional
  `redis` extra, then relock with uv 0.13.5 (R1, D1). Verify: `uvx --from uv==0.13.5 uv lock --check`,
  `uv sync --locked`, and a python check printing versions shows `mcp-service-kit` 0.4.1 and
  FastMCP within `>=4.1.3,<4.3`.

### 2. Server configuration

- [ ] 1.2 Add `WeatherServerConfig(BaseServerConfig)` in `mcp_weather/config.py` with
  `tool_discovery` defaulting to `eager` and use it for `AppConfig.server`; add
  `tests/test_config.py` covering the default and `MCP_TOOL_DISCOVERY=dynamic` override (R2, D2).
  Verify: `uv run pytest tests/test_config.py`.

- [ ] 1.3 Keep the `create_main_with_modes` wiring compatible with v0.4.1 and add
  `tests/test_server.py` covering HTTP startup refusal with auth enabled, HTTP success with auth
  disabled, and the `/mcp` endpoint URL (R3, D5). Verify: `uv run pytest tests/test_server.py` and
  `uv run mcp-weather --mode http --port 3999` exits nonzero before serving.

### 3. HTTP launch paths

- [ ] 1.4 Add `--no-auth` and `--tool-discovery eager` to the HTTP command in `compose.yaml`,
  `run-server.sh`, and both Kubernetes manifests; change `.vscode/mcp.json` and comments to
  `http://localhost:3000/mcp` (no trailing slash) (R4, D5). Verify: inspect the diffs and run
  `rg -n -- '--no-auth|--tool-discovery|/mcp' compose.yaml run-server.sh examples/kubernetes .vscode`
  shows every path updated.

## Rollout

None beyond the plan's Rollout & rollback.
