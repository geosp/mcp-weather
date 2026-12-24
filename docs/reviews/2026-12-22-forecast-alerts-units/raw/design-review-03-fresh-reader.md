# Review Report

## From the Summary

This change implements issue #7 as the v0.5.0 contract, expanding the MCP server from two tools to four: a rolling `get_hourly_weather` (default `hours=12`) in the resolved timezone, a typed `get_daily_weather` for 1–16 local days, and a separate typed `get_weather_alerts` with explicit status/coverage so outages or unsupported locations are never reported as "no alerts." Both forecast tools gain explicit metric/imperial/auto units, richer Open-Meteo variables, offset-aware timestamps, and provenance, and all four successful results carry a per-call `request_id`; existing field names remain while `weather`/`weather_code`/wind direction and missing current time become nullable, and timestamps gain offsets as documented schema changes. The motivation implied by the Summary is to replace what the current hourly tool does today and to avoid unsound "all clear" claims; the main risks named are DST/fixed-offset boundary handling, alert status/ordering, unit metadata drift, payload growth, log leakage, and stale instructions, addressed by frozen clocks, provider fakes, unit/doc checks, log tests, size budgets, and a live record.

## From the whole plan

The plan replaces the v0.4.0 two-tool API with four tools: it fixes `get_hourly_weather` to return upcoming local hours from the next local-hour boundary using `forecast_hours=hours+1`, adds `get_daily_weather` (1–16 local days, default 7) and `get_weather_alerts` (NWS `/points` coverage check then `/alerts/active?point=`), and adds validated `metric`/`imperial`/`auto` units to both forecast tools. It also adds documented Open-Meteo variables, nullable weather fields, offset-aware RFC 3339 timestamps, provenance fields, per-call `request_id` in all four success schemas (not error envelopes), log redaction and correlation middleware, updated instructions/docs/config, version 0.5.0, offline tests, and a recorded live check before delivery. It is driven by the observed defects in v0.4.0—morning requests returning already-elapsed hours, no daily outlook, no official alerts, no imperial units/provenance/correlation—and by the rule that forecast responses cannot justify "no alerts". Decisions D1–D8 fix the contract, failure taxonomy (`tool_error`/`internal_error` for forecasts, typed `unavailable`/`unsupported` for alerts), NWS headers/timeouts/2 MiB cap, and owner-only merge/tag/publication.

## How the existing system works, per this plan

The server currently exposes two tools, `get_hourly_weather` and `geocode_location`, on an `mcp-service-kit` base with eager tool discovery as the ADR-0001 default and an optional dynamic mode exposing `search_tools`/`call_tool`/`get_instructions`. The v0.4.0 hourly tool requests `forecast_days=1` and slices the first 12 entries, so a morning request returns mostly elapsed hours from midnight; it also provides no daily forecasts, alerts, imperial units, offset-aware instants, provenance, or correlation. The existing code already has shared validated models (`LocationInfo`/`LocationData` in `mcp_weather/shared/models.py`), a memory/Redis geocoding cache for resolved coordinates/timezone/country, `WeatherMCPServer.create_middleware()`, `WeatherAPIConfig`, and structured kit error envelopes; legacy cache entries may lack `country_code` or timezone ("auto") and older behavior included defaulting `weather`/`weather_code`/wind direction/current time (e.g., direction to `N`), an old empty-forecast `{}` test, and raw upstream-body logging. The plan says current Open-Meteo hourly behavior depends on `forecast_days=1`, and that v0.4.0 is the baseline for payload-size comparison.

## Summary vs plan

- **Major** — Summary omits the documentation/instruction/release scope: R9 and R10 (and "What changes") require updated instructions, README/QUICKSTART/config/client/examples/compose/Kubernetes, `docs/decision-log.md`, version 0.5.0, and the recorded live check; the Summary mentions none of these beyond "v0.5.0 contract".
- **Minor** — Summary lists six "main risks" but the Risks section also names network-reaching/flaky tests and egress/load issues; the Summary's mitigation list omits the outbound guard and rollout egress guidance.
- **Minor** — Summary says only alerts have "explicit status/coverage", omitting key behavior in R5/R7/D2: NWS is the provider, coverage is always present with true/false/null semantics, alerts are uncached and make two provider requests per call, and oversized responses fail `unavailable`.
- **Minor** — Summary says "Tests stay offline", which sits uneasily with R10's required recorded live check; the plan never reconciles the two or states that the live check is exclusively manual.
- **Minor** — Summary says both forecast tools gain explicit units but omits the default metric behavior; "What changes" gives `get_daily_weather(..., units="metric")` but does not state hourly's default `units`, which appears only in R2/D3.

## Sections you couldn't paraphrase

None. All sections, including D1's boundary algorithm and the Terms, were paraphrased; D1's wording is dense but parseable (see Readability).

## Project-specific terms/components/decisions used but never explained

- **Major** — ADR-0002 and the "ADR-0002 departure" (D7, R9, Assumptions, Decision log): the plan never states what ADR-0002 accepted or what specifically is being departed from, only linking a title.
- **Minor** — "NWS", "Problem Details", "InvalidPoint", "WMO code" (D6), "`cwa`" (D4), and "`forecastZone`" are used without expansion or definition.
- **Minor** — `LocationRequest` and `ToolError` (D7, Error taxonomy) are used as if defined, but the plan gives no definition or signature.
- **Minor** — `notes.md#d1`–`d8` are cited as authoritative details throughout Decisions without the plan explaining what `notes.md` is or that it is required input.
- **Minor** — "contract lens", "failure/scope lenses", "saved reports gate done" (Terms, Review profile/lenses) are opaque review-process jargon.
- **Nit** — `ci-ok` (Rollout) is never defined in the plan.
- **Nit** — `caplog.records` and "record `extra`" (R10/D5) are logging jargon used without explanation.

## Disconnections between parts

- **Major** — Frontmatter declares `design_review: { status: changes-requested, rounds: 2, last: 2026-12-22 }`, while the Decision log says "Design review rounds 1–2 fixes applied"; it is unclear whether review is still requesting changes, whether fixes are awaiting re-review, or whether this draft is approved to implement.
- **Major** — R5 says "invalid location or geocoding failure ... existing structured `tool_error` remains", while D7/R7 say alert failures are typed `unavailable` and only valid NWS invalid-point is `unsupported`; the plan does not clearly separate geocoding/coordinate-invalid input from NWS coverage failure or state which wins when geocoding fails versus `/points` fails.
- **Major** — R10's live check requires comparing v0.4.0 and new hourly "using the same location/time/fixture" and recording bytes/ratio, but live Open-Meteo data changes with wall-clock time; the plan does not define how a live check fixes location/time/fixture or how it relates to the frozen-clock offline tests.
- **Minor** — D1 requests `forecast_hours=hours+1` without explaining why the extra hour is needed or how the requested window's start aligns with the computed boundary (especially when now is exactly on a boundary), leaving the boundary logic and the provider request only loosely connected.
- **Minor** — D2 says alerts "reusing geocoding" and resolves legacy timezone from provider/`/points`, while R5 says repeat alert calls hit the provider "with cache unchanged"; it is unclear whether the alert path may use cached geocoding (possibly stale) and what exactly "cache unchanged" forbids.
- **Minor** — Terms say issue-requested lenses "are recorded as owner request", whereas R10 says they are "recorded in `reviews.md` per `docs/reviews/README.md`"; the recording location is inconsistent.
- **Minor** — The Phases table (01–04, task counts) has no mapping to R1–R10/D1–D8, so requirements-to-phase traceability is absent.
- **Nit** — Live evidence is referenced both as "2026-12-22 live probes are in notes d1/d2" (Assumptions) and as the demo README record (R10), without clarifying whether the probes are distinct from the recorded check.

## Readability

- **Major** — R1 final bullet packs defaults, bounds/type rejection, null padding, malformed-core detection, short/empty-time behavior, and the old-test rewrite into one convoluted Given/Then; split into separate requirements.
- **Major** — R5 second bullet nests `/points` versus `/alerts` failure branches and the three coverage states in one long sentence; enumerate as separate conditions or a table.
- **Major** — R10 second bullet is a single overloaded sentence covering the demo path, required sections, exact `json.dumps` expression, v0.4.0 tag/worktree baseline, shared location/time/fixture, bytes/ratio, 4× budget, multi-alert payload, oversize behavior, and "no compact format".
- **Major** — R6 third bullet's ordering rule ("sorted by severity rank, urgency rank, then `id` and provider index") is ambiguous about tie-break priority (is `id` before provider index, or are both tie-breakers, and in what order?) and about how all unknown/case variants rank; spell out the sort key.
- **Major** — Terms "Review profile/lenses" is grammatically unclear ("recorded as owner request and saved reports gate done") and cannot be acted on as written.
- **Minor** — R7 second bullet combines 400/404, `InvalidPoint`, gateway/proxy/malformed responses, network/timeout/5xx, malformed coverage/alerts, and "no all-clear" in one sentence.
- **Minor** — R8 third bullet mixes two fixed provenance strings, log-redaction rules, correlation behavior, and error-envelope exclusions; split schema/provenance from logging rules.
- **Minor** — D4 lists multiple additive schema rules, nullable changes, mappings, and exclusions in one paragraph; break into a table or bullets.
- **Minor** — D1's algorithm ("inject local offset at now, floor local time, add one absolute hour if elapsed") is dense and its "if elapsed" condition is ambiguous.
- **Minor** — Terms "Coverage" is one sentence with nested parentheticals and three-valued semantics; split into status definitions.
- **Minor** — Status/coverage semantics are repeated across Terms, R5, R7, D2, and Assumptions; unit defaults are repeated across "What changes", R2, D3, and Assumptions; consolidate to reduce drift.
- **Nit** — R2's first bullet repeats "default to metric" already stated in the lead sentence.
- **Nit** — Appending "Details: notes.md#dN" to every decision adds clutter and forces a reader to leave the plan for rationale.