---
phase: 4
title: Docs, release, live verification, and final review
status: draft
branch: null
base: null
delivers: [R9]
design_review: { status: none, rounds: 0, last: null }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 04 · Docs, release, live verification, and final review

## Goal

Documentation, client/examples, version/lock, and agent status match the four-tool v0.5.0 contract;
offline checks and a recorded live smoke check/output-size comparison are complete, and the
integrated work passes the final focused review with a PR linked to issue #7.

## Tasks

- [ ] 4.1 Update `README.md`, `QUICKSTART.md`, `AGENTS.md` status, module/feature READMEs,
  configuration reference, client script/tool docs, examples/compose/Kubernetes README version
  references, and launch-doc scan lists for all four tools, units/auto, rolling/daily semantics,
  alert status/coverage, timestamps/provenance/correlation, NWS env vars, and limitations (R9 part).
  Verify: doc/client/config tests and `rg` stale-pattern checks pass.
- [ ] 4.2 Bump `[project].version` to `0.5.0` in `pyproject.toml`, relock with the project's
  documented uv lock command, update version examples/tests (`tests/test_versions.py`) (R9, D8).
  Verify: `uvx --from uv==0.13.5 uv lock --check`, `uv sync --locked`, and version tests pass.
- [ ] 4.3 Run the documented AGENTS checks from a clean checkout and record a manual live smoke
  check in `docs/demos/2026-12-22-forecast-alerts-units/README.md` covering rolling hourly, daily,
  metric/imperial/auto, added variables, timezone/offset/provenance/request ID, and NWS
  supported/unsupported/empty lookups where available; include the bounded representative
  output-size comparison against v0.4.0 `get_hourly_weather` hours=12 without a compact format
  (R9 part; notes.md#d9). Verify: checks pass and the demo record exists with observed
  results/limitations.
- [ ] 4.4 Run the final focused contract/failure/scope implementation review on the integrated
  branch using fresh reviewers, save/record reports per `docs/reviews/README.md`, resolve any
  Blocker/Major findings, and prepare/open the PR linked `Closes #7` after owner confirmation (R9,
  D8). Verify: review records saved, required checks green, PR description uses the template and
  does not include merge/tag automation.

## Rollout

None beyond the plan's Rollout & rollback.
