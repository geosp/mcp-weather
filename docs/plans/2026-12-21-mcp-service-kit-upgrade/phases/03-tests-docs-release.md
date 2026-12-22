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

The suite proves the upgraded behavior offline, docs and the client script describe the new
contract, and the project is ready for the owner's v0.4.0 release.

## Tasks

### 1. Test coverage

- [ ] 3.1 Add offline cache and no-network tests: memory and none backends, geocoding cache
  hit/miss, and an outbound HTTP guard proving no test reaches the network (R7, D6). Verify:
  `uv run pytest`.

### 2. Client and docs

- [ ] 3.2 Update `tools/test_weather_mcp_client.py` to default to `http://localhost:3000/mcp`, read
  `structuredContent`, surface structured error codes, and update `test-mcp.sh` help text (R8).
  Verify: script argument parsing works and the code passes ruff and mypy checks.

- [ ] 3.3 Update `README.md`, `QUICKSTART.md`, and any remaining feature instruction text for
  `/mcp`, `--no-auth`/`MCP_AUTH_ENABLED`, eager discovery default with dynamic opt-in, typed
  models, structured errors, and the Unlicense (R8). Verify: `rg` checks show no stale `/mcp/`,
  MIT, or "Dictionary" return references.

- [ ] 3.4 Set `[project].version` to `0.4.0` in `pyproject.toml` and update release example
  references in docs/compose from `0.3.0` to `0.4.0` (D7). Verify: `uv run python -c` prints the
  project metadata version 0.4.0 and `uv lock --check` passes.

### 3. Verification

- [ ] 3.5 Run the documented checks in a clean checkout of the branch and record a manual HTTP
  smoke check in `docs/demos/2026-12-21-mcp-service-kit-upgrade/README.md` (machine, versions, who
  ran it, commands, observed output; note if Open-Meteo is unreachable) (R7, R8). Verify: all
  checks pass and the demo record exists.

## Rollout

None beyond the plan's Rollout & rollback.
