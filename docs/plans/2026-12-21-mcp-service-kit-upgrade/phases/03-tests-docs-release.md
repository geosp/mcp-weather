---
phase: 3
title: Tests, docs, and release readiness
status: impl-reviewed
branch: feat/3-tests-docs-release
base: 7ce43d3718f5ac1963b22b70e726aa3509bc9eea
delivers: [R7, R8]
design_review: { status: passed, rounds: 2, last: 2026-12-21 }
impl_review: { status: passed, rounds: 1, last: 2026-12-21 }
approved: 2026-12-21
---

# Phase 03 · Tests, docs, and release readiness

## Goal

The suite proves the upgraded behavior offline, docs and the client script describe the new
contract, and the project is ready for the owner's v0.4.0 release.

## Tasks

### 1. Remaining tests

- [x] 3.1 Add offline cache tests for `WeatherMCPService._create_cache()` memory/none backends,
  geocoding cache hit/miss with a monkeypatched geocoder, `LocationData` round-trip and legacy dict
  missing `cached_at`, and `WEATHER_CACHE_BACKEND` env coverage (R7, D6). Add a suite-wide outbound
  HTTP guard in `tests/conftest.py` that patches the imported `ClientSession` names in
  `weather_service.py`, `geocoding_service.py`, and `features/geocoding/tool.py` to block outbound
  request methods (`get`/`_request`) while allowing session construction/context entry; include a
  self-test proving an unguarded request fails and a stub-based contract call succeeds. Verify:
  `uv run pytest`.

### 2. Client and docs

- [x] 3.2 Update `tools/test_weather_mcp_client.py` to default to `http://localhost:3000/mcp`, read
  `structuredContent`, surface structured error codes, update its docstring to mention `--no-auth`,
  and update `test-mcp.sh` help text. Verify: `uv run ruff check tools/test_weather_mcp_client.py`
  and `uv run python tools/test_weather_mcp_client.py --help`.

- [x] 3.3 Update `README.md`, `QUICKSTART.md`, feature `instructions.md` files, `setup-dev.sh` (use
  `uv sync --locked` and remove the unpinned `fastmcp` install), `test-mcp.sh`, `examples/README.md`,
  Kubernetes READMEs, module docstrings in `mcp_weather/server.py` and `mcp_weather/__init__.py`,
  and `.vscode/mcp.json` comments; fix the Unlicense wording, stale `v0.1.0` references, compose
  host port 3001 vs local 3000, URLs ending in `/mcp`, and HTTP examples with `--no-auth` (R8, D7).
  Verify: `rg` checks show no `/mcp/`, no `MIT`, no `Dictionary`, no `v0.1.0` in `README.md`, no
  unpinned `fastmcp` install in `setup-dev.sh`, and `--no-auth` in HTTP examples.

- [x] 3.4 Set `[project].version` to `0.4.0` in `pyproject.toml`, update release examples from
  `0.3.0` to `0.4.0`, extend `tests/test_versions.py` to assert mcp-weather metadata `0.4.0`, and
  relock with `uvx --from uv==0.13.5 uv lock` (D7). Verify: `uvx --from uv==0.13.5 uv lock --check`
  and `uv run pytest tests/test_versions.py` pass.

### 3. Verification

- [x] 3.5 Run the documented checks from `AGENTS.md` in a clean checkout and record a manual HTTP
  smoke check in `docs/demos/2026-12-21-mcp-service-kit-upgrade/README.md` covering
  the auth-refusal command, startup with `--no-auth` at `/mcp`, one successful client call, and one
  structured error; update the `AGENTS.md` project status line (R7, R8). Verify: checks pass and the
  demo record exists.

## Rollout

None beyond the plan's Rollout & rollback.
