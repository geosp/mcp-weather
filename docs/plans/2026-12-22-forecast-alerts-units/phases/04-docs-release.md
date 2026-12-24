---
phase: 4
title: Docs, release, live verification, and final review
status: impl-reviewed
branch: feat/7-docs-release
base: 4e30eb7760d32ae227c4c03f182527ba2bf6412b
delivers: [R9, R10]
design_review: { status: passed, rounds: 6, last: 2026-12-23 }
impl_review: { status: passed, rounds: 2, last: 2026-12-24 }
approved: 2026-12-23
---

# Phase 04 · Docs, release, live verification, and final review

## Goal

Docs, client/examples, and version/lock match the four-tool v0.5.0 contract; offline checks plus
recorded live smoke and fixture-backed output-size checks are complete; final review passes and a
PR linked to issue #7 is prepared.

## Tasks

- [x] 4.1 Update `README.md`, `QUICKSTART.md`, `AGENTS.md` status, module READMEs, configuration
  reference (including `WEATHER_NWS_*` settings/defaults in deployment examples/manifests),
  client script/tool docs, examples/compose/Kubernetes READMEs, and launch-doc lists for all four
  tools, units/auto mapping, rolling/daily semantics, alert status/coverage/ordering/limits,
  timestamps/provenance/correlation, NWS env vars/egress/up to three upstream requests (1 fresh geocoding + up to 2 NWS), nullable-weather/time
  and timestamp changes, and limitations; verify the ADR-0002 departure/qualification row in
  `docs/decision-log.md` qualifies both earlier provider rows (R9 part, D7, D8). Extend
  `tests/test_docs.py` pytest content/stale assertions for module READMEs/compose/version/launch
  paths and instruction wording. Verify: doc/client/config tests and stale-pattern checks pass.
- [x] 4.2 Bump `[project].version` to `0.5.0` in `pyproject.toml`, relock with `uvx --from
  uv==0.13.5 uv lock` (document command in root `AGENTS.md` if missing), ensure `tzdata`
  dependency/CI check if system tzdata is absent, update version examples/tests, and assert default
  `nws_user_agent` derives from package version via existing `importlib.metadata.version`/
  `PackageNotFoundError` fallback (matching `mcp_weather.__version__`/metadata). Verify:
  `uvx --from uv==0.13.5 uv lock --check`, `uv sync --locked`, version/UA tests pass.
- [x] 4.3 Run documented AGENTS checks from clean checkout and record in
  `docs/demos/2026-12-22-forecast-alerts-units/README.md`: Result, Machine, Versions, Who ran it,
  Commands, Observations (rolling hourly/daily, units/auto, variables, timezone/offset/provenance/
  request ID, and observed status `success` incl. empty/`unsupported`/`unavailable` for each
  attempted NWS lookup). Record fixture-backed output-size comparison using one local frozen
  Open-Meteo fixture server including `/v1/search` geocoding (or pre-seeded cache), v0.4.0 from tag
  `v0.4.0` in a temporary worktree/venv and new version with same location/time/fixture and pinned
  clock, asserting both return 12 hourly entries and geocoding never hits network; serialize
  `structuredContent` with `json.dumps(..., separators=(",", ":"), ensure_ascii=False).encode("utf-8")`
  for hourly `hours=12` (acceptance bytes <=4x v0.4.0; >4x fails unless owner-approved trimming/
  justification recorded), plus fixture-backed mapped multi-alert payload and oversize behavior; no
  compact format (R10 part, notes.md#d9). Verify: checks pass and record has all required fields.
- [x] 4.4 Run final implementation review per profile contract lens and record issue-requested
  extra failure/scope lenses in `reviews.md` per `docs/reviews/README.md`; fresh reports saved,
  Blocker/Major resolved; record close-time ADR review/superseding-ADR decision; use `github-pr` to
  prepare PR linked `Closes #7` after owner confirmation with template/plan-trace/tests/manual-check
  evidence and no merge/tag automation (R10, D8). Verify: reports saved, required checks green, PR
  complete, owner-only merge/tag/publication handoff.

## Rollout

None beyond the plan's Rollout & rollback; document NWS egress/up to three uncached upstream requests
per alert call (one fresh geocoding + up to two NWS) and run AGENTS checks from clean checkout before first implementation review; ensure tzdata/
runtime check and record ADR review at close.
