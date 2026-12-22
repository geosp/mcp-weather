---
phase: 3
title: Tests, docs, and release readiness
status: draft
branch: null
base: null
delivers: [R7, R8]
design_review: { status: none, rounds: 0, last: null }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 03 · Tests, docs, and release readiness

## Goal

The suite proves the upgraded behavior offline, launch docs and the client script describe the new
contract, and the project is ready for the owner's v0.4.0 release.

## Tasks

### 1. Remaining tests

- [ ] 3.1 Add offline cache tests for `WeatherMCPService._create_cache()` memory/none backends and
  geocoding cache hit/miss with a monkeypatched geocoder; add an outbound HTTP guard that patches
  the `ClientSession` bindings imported in `weather_service.py`, `geocoding_service.py`, and
  `features/geocoding/tool.py`, with a self-test that an unguarded attempt raises; confirm the
  version test from task 1.1 is collected (R7, D6). Verify: `uv run pytest`.

### 2. Client and docs

- [ ] 3.2 Update `tools/test_weather_mcp_client.py` to default to `http://localhost:3000/mcp`, read
  `structuredContent`, surface structured error codes, and update `test-mcp.sh` help text. Verify:
  `uv run ruff check tools/test_weather_mcp_client.py` and `uv run python tools/test_weather_mcp_client.py --help`.

- [ ] 3.3 Update launch docs for `/mcp`, `--no-auth`/`MCP_AUTH_ENABLED`, eager default and dynamic
  opt-in, typed models, structured errors, and the existing Unlicense correction in
  `README.md`, `QUICKSTART.md`, feature `instructions.md` files, `setup-dev.sh`, `test-mcp.sh`,
  `examples/kubernetes/**/*.md`, and `examples/kubernetes/weather-mcp-mcp.yml` embedded config
  (R8, D7). Verify: `rg -n '/mcp/' README.md QUICKSTART.md setup-dev.sh test-mcp.sh examples .vscode tools` and
  `rg -n 'MIT|Dictionary' README.md QUICKSTART.md mcp_weather/features` return no matches after
  the edits, and `/mcp` URLs and `--no-auth` appear in the expected docs.

- [ ] 3.4 Set `[project].version` to `0.4.0` in `pyproject.toml`, update release example references
  in docs/compose from `0.3.0` to `0.4.0`, and extend `tests/test_versions.py` to assert the
  installed `mcp-weather` metadata is `0.4.0` (D7). Verify: `uv sync --locked`,
  `uv run pytest tests/test_versions.py`, and `uvx --from uv==0.13.5 uv lock --check` pass.

### 4. Verification

- [ ] 3.5 Run the documented checks from `AGENTS.md` in a clean checkout of the branch; record a
  manual HTTP smoke check in `docs/demos/2026-12-21-mcp-service-kit-upgrade/README.md` covering the
  auth-refusal command, startup with `--no-auth` at `/mcp`, and the client script (note if
  Open-Meteo is unreachable); update the `AGENTS.md` project status line for the closing plan
  (R7, R8). Verify: all checks pass and the demo record exists.

## Rollout

None beyond the plan's Rollout & rollback.
