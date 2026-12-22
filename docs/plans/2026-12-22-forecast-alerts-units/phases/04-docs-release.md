---
phase: 4
title: Docs, release, live verification, and final review
status: draft
branch: null
base: null
delivers: [R9, R10]
design_review: { status: changes-requested, rounds: 2, last: 2026-12-22 }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 04 · Docs, release, live verification, and final review

## Goal

Documentation, client/examples, version/lock, and agent status match the four-tool v0.5.0
contract; offline checks and a recorded live smoke check/output-size comparison are complete, and
the integrated work passes the final focused review with a PR linked to issue #7.

## Tasks

- [ ] 4.1 Update `README.md`, `QUICKSTART.md`, `AGENTS.md` status, module/feature READMEs,
  configuration reference, client script/tool docs, examples/compose/Kubernetes README version
  references, and launch-doc scan lists for all four tools, units/auto, rolling/daily semantics,
  alert status/coverage, timestamps/provenance/correlation, NWS env vars, nullable-weather and
  timestamp-format changes, and limitations (R9 part). Verify: doc/client/config tests and `rg`
  stale-pattern checks pass; geocoding instructions include `request_id`.
- [ ] 4.2 Bump `[project].version` to `0.5.0` in `pyproject.toml`, relock with the project's
  documented uv lock command, update version examples/tests, and keep release tag/publication
  owner-only (R9, D8). Verify: `uvx --from uv==0.13.5 uv lock --check`, `uv sync --locked`, and
  version tests pass.
- [ ] 4.3 Run the documented AGENTS checks from a clean checkout and record a manual live smoke
  check in `docs/demos/2026-12-22-forecast-alerts-units/README.md` stating Result, Machine,
  Versions, Who ran it, Commands, and Observations for rolling hourly, daily, metric/imperial/auto,
  added variables, timezone/offset/provenance/request ID, and NWS supported/unsupported/empty
  lookups where available; include serialized `structuredContent` byte comparison for v0.4.0 vs
  new hourly `hours=12` (budget ≤4×) and a representative mapped alert payload, documenting any
  justified growth without adding a compact format (R10 part, notes.md#d9). Verify: checks pass
  and demo record contains all required fields/observations.
- [ ] 4.4 Run the final focused implementation review per the repository profile (contract lens)
  and record the issue-requested extra failure/scope lenses in `reviews.md` per
  `docs/reviews/README.md`, using fresh reviewers and saving reports; resolve Blocker/Major
  findings, then prepare/open the PR linked `Closes #7` after owner confirmation (R10, D8). Verify:
  review records saved, required checks green, PR template completed, merge/tag automation absent.

## Rollout

None beyond the plan's Rollout & rollback.
