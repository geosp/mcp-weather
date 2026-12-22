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

The project runs on mcp-service-kit v0.4.1 with eager discovery by default; eager/dynamic env and
CLI overrides work; HTTP startup requires explicit no-auth; every HTTP launch path passes no-auth
and eager flags and targets `/mcp`.

## Tasks

### 1. Dependency

- [ ] 1.1 Update both `mcp-service-kit` pins in `pyproject.toml` to `v0.4.1` (keep the optional
  `redis` extra), relock with uv 0.13.5, and add `tests/test_versions.py` asserting the installed
  `mcp-service-kit` metadata is `0.4.1` and FastMCP satisfies `>=4.1.3,<4.3` (R1, D1, R7). Verify:
  `uvx --from uv==0.13.5 uv lock --check`, `uv sync --locked`, `uv run pytest tests/test_versions.py`.

### 2. Server configuration

- [ ] 1.2 Add `WeatherServerConfig(BaseServerConfig)` in `mcp_weather/config.py` with
  `tool_discovery` defaulting to `eager`; use it for `AppConfig.server`. Add `tests/test_config.py`
  covering the default, `MCP_TOOL_DISCOVERY=dynamic`, and `--tool-discovery dynamic` parsed with
  the kit parser then applied via `apply_cli_args_to_environment` (R2, D2, R7). Verify:
  `uv run pytest tests/test_config.py`.

- [ ] 1.3 Keep the `create_main_with_modes` wiring compatible with v0.4.1 and add
  `tests/test_server.py`: auth-enabled HTTP app creation raises the kit auth error; `--no-auth` via
  parser/apply and `MCP_AUTH_ENABLED=false` both allow app creation, make `http_endpoint_url()` end
  in `/mcp`, and emit the kit no-auth warning (caplog) (R3, D5, R7). Verify:
  `uv run pytest tests/test_server.py` and `uv run mcp-weather --mode http --port 3999` exits
  nonzero before serving.

### 3. HTTP launch paths

- [ ] 1.4 Add `--no-auth` and `--tool-discovery eager` to the HTTP command in `compose.yaml`
  (before `"$@"` in `run-server.sh`), `examples/kubernetes/manifests/mcp-dynamic/02-deployment.yaml`,
  and `examples/kubernetes/weather-mcp-mcp.yml`; update the embedded VS Code config in
  `weather-mcp-mcp.yml` and `.vscode/mcp.json` to a `/mcp` URL; update comments to
  `http://localhost:3001/mcp` for compose (host port 3001) and `http://localhost:3000/mcp` for
  local runs (R4, D5, R8). Verify: `rg -n -- '--no-auth|--tool-discovery' compose.yaml run-server.sh examples/kubernetes` shows every path, and
  `rg -n '/mcp/' compose.yaml run-server.sh examples/kubernetes .vscode` returns no matches.

## Rollout

None beyond the plan's Rollout & rollback.
