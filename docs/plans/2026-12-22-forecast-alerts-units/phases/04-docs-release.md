---
phase: 4
title: Docs, release, live verification, and final review
status: draft
branch: null
base: null
delivers: [R9, R10]
design_review: { status: changes-requested, rounds: 5, last: 2026-12-22 }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 04 · Docs, release, live verification, and final review

## Goal

Documentation, client/examples, and version/lock match the four-tool v0.5.0 contract; offline checks
and recorded live smoke/output-size checks are complete; final focused review passes and a PR linked
to issue #7 is prepared.

## Tasks

- [ ] 4.1 Update `README.md`, `QUICKSTART.md`, `AGENTS.md` status, module READMEs, configuration
  reference, client script/tool docs, examples/compose/Kubernetes README version references, and
  launch-doc lists for all four tools, units/auto mapping, rolling/daily semantics, alert status/
  coverage/ordering/limits, timestamps/provenance/correlation, NWS env vars/egress/two-request
  load, nullable-weather/time and timestamp changes, and limitations; verify/add the ADR-0002 departure/qualification interface row in `docs/decision-log.md` (new row
  qualifying the earlier project row) (R9 part, D7, D8). Verify: doc/client/config tests, content assertions for required instructions, and `rg`
  stale-pattern checks (old two-tool catalog/launch paths/version refs/module READMEs/compose) pass.
- [ ] 4.2 Bump `[project].version` to `0.5.0` in `pyproject.toml`, relock with `uvx --from uv==0.13.5 uv lock` (document command in root `AGENTS.md` if missing),
  update version examples/tests, and assert default `nws_user_agent` derives from package version via existing `importlib.metadata.version`/`PackageNotFoundError` fallback (matching `mcp_weather.__version__`/metadata) so it cannot drift (R7/R9, D8). Verify:
  `uvx --from uv==0.13.5 uv lock --check`, `uv sync --locked`, version/UA tests pass.
- [ ] 4.3 Run documented AGENTS checks from clean checkout and record a manual live smoke check in
  `docs/demos/2026-12-22-forecast-alerts-units/README.md` stating Result, Machine, Versions, Who
  ran it, Commands, and Observations for rolling hourly, daily, metric/imperial/auto, added
  variables, timezone/offset/provenance/request ID, and NWS supported/unsupported/empty lookups
  where available; separately record fixture-backed reproducible output-size comparison using a
  local frozen Open-Meteo fixture server, v0.4.0 from its tag/commit in a temporary worktree/venv
  and new version with same location/time/fixture, exact `json.dumps(...)` bytes/ratio for hourly
  `hours=12` (budget ≤4×), mapped multi-alert payload, and oversize behavior, no compact format
  (R10 part, notes.md#d9). Verify: checks pass and record has all required fields and
  observations.
- [ ] 4.4 Run final implementation review per profile contract lens and record the issue-requested
  extra failure/scope lenses in `reviews.md` per `docs/reviews/README.md`, using fresh reviewers and
  saving verbatim reports; resolve Blocker/Major findings; use the `github-pr` skill to prepare a PR
  linked `Closes #7` after owner confirmation, with template, plan trace, tests, and manual-check
  evidence, and merge/tag automation absent (R10, D8). Verify: review records saved, required checks
  green, PR template complete, owner-only merge/tag/publication handoff.

## Rollout

None beyond the plan's Rollout & rollback; document NWS egress/uncached two-request load and run
AGENTS checks from clean checkout before first implementation review.
