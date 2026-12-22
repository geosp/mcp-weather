## From the Summary

The plan implements issue #7 as the v0.5.0 contract, expanding the two-tool catalog (`get_hourly_weather`, `geocode_location`) to four with a rolling hourly tool (default `hours=12`), a typed daily tool (1–16 local days, default metric), and a separate typed NWS alerts tool. The alert contract uses explicit `success`/`unavailable`/`unsupported` status, true/false/null coverage, uncached two-request lookups, a 2 MiB cap, and no all-clear on failure. Both forecast tools add metric/imperial/auto units, richer Open-Meteo variables, offset-aware timestamps, and provenance, while all four successful results carry a per-call `request_id`; existing field names stay, with nullable weather/code/direction/current time and offset timestamps documented as schema changes. Offline tests stay deterministic alongside a manual live record, docs/instructions/config/decision-log/version 0.5.0 are updated, the owner keeps merge/tag/publication, and the named risks are DST boundaries, alert status/ordering, unit metadata drift, payload growth, log leakage, stale instructions, outbound-guard bypass, and NWS egress/load.

## From the whole plan

The plan builds R1–R10, terms, decisions D1–D8, assumptions, risks, rollout, and a four-phase delivery table. Key mechanics are an absolute local-hour boundary algorithm from `forecast_hours=hours+1` and `timeformat=unixtime`, daily dates using request-time fixed offset with IANA sunrise/sunset, provider unit-metadata validation, additive nullable schemas, an NWS `/points` + `/alerts/active` status/coverage machine, middleware correlation, and decode-outside-network fixes. Offline tests must cover R1–R9, with separate manual live and reproducible output-size records. Several sections defer detailed mechanics to `notes.md`, and delivery remains owner-controlled through one PR.

## How the existing system works, per this plan

Currently the server exposes `get_hourly_weather` and `geocode_location`, with eager discovery as the ADR-0001 default. The v0.4.0 hourly tool requests `forecast_days=1` and slices the first 12 entries, so morning calls return mostly elapsed hours; it lacks daily forecasts, official alerts, imperial units, offset-aware instants, provenance, and correlation. Geocoding resolves places through shared validation models and a memory/Redis cache with `LocationInfo`/`LocationData`, while the kit maps `ToolError` to `tool_error` and malformed/unexpected failures to `internal_error` under ADR-0002. The prior kit upgrade is complete, and the existing fields and provider contracts are the baseline for additive changes.

## Summary vs plan

- **Major — Summary (line 21) and Rollout (line 247) vs R5/D2:** “uncached two-request lookups” and “each alert call makes two uncached NWS requests” overstate the failure paths; validation/geocoding failures make no NWS request, and `/points` failure or `InvalidPoint` short-circuits before `/alerts/active`. The qualified behavior is missing.
- **Minor — Summary (line 21) vs Terms/R5:** “coverage true/false/null” implies the `coverage` value itself is tri-state, but the plan defines `coverage` as an always-present object whose `supported` member is true/false/null. A schema-level consequence is not stated in the Summary.
- **Minor — Summary (line 22) vs R8 (line 173):** the Summary says both forecast tools add provenance without noting that daily intentionally omits `current_source`. The daily exception is only in the requirements.

## Sections you couldn't paraphrase (each Blocker)

None.

## Unexplained project-specific terms/components/decisions

- **Major — R7 line 165, D2 line 199, Terms line 77:** “valid NWS Problem Details `InvalidPoint` 400/404” has no acceptance rule. Missing HTTP content-type/body requirements, required JSON fields, exact `type`/`code` matching, and malformed-body criteria; without them, a gateway 400/404 can be misclassified as `unsupported` instead of `unavailable`.
- **Major — D4 line 207 `requested_hours`:** appears only in D4 as an additive field. Missing type, meaning (requested vs returned count), applicability to hourly/daily, and presence in summary, requirements, and tests.
- **Major — R8 line 172 `current_age_seconds`:** name and null conditions are given, but the reference instant, sign, rounding/precision, and exact formula are undefined.
- **Minor — D3 line 203 `UnitChoice`/`UnitSystem` profiles:** undefined types/profiles and where they live; unclear whether they are validation objects, request models, or mapping tables.
- **Minor — Terms line 94 `LocationData`:** referenced as validated records but not defined or related explicitly to `LocationInfo`.
- **Minor — D6 line 215 `WindDirection`:** shared model/type is named without fields or ownership.
- **Minor — D8 line 223 `WeatherAPIConfig`:** unclear whether this is an existing class being extended or a new component.
- **Minor — Summary line 28 “outbound guard bypass”:** the guard is defined in Terms, but “bypass” has no concrete scenario or detection requirement.
- **Minor — R4 line 139 `is_day`:** value encoding (0/1 versus boolean) and whether it is preserved when absent are unspecified.

## Disconnections between parts

- **Major — D4 line 207 vs Summary/What changes/R8/R10:** D4’s additive field list omits `retrieved_at`, `current_age_seconds`, offset timestamps, and the nullable schema changes, yet adds `requested_hours`, which no requirement or test list mentions. A single authoritative output-schema list is missing.
- **Major — R6 line 158 and D2 line 199 sorting rule:** “other strings rank after known casefold” does not define numeric ranks or how unrecognized severity/urgency strings compare to each other, while the deterministic ordering is a public contract. Tie-breaking after that point is also unclear.
- **Major — Terms lines 74–76 vs D3 line 203:** Terms resolves alert `timezone` from a valid IANA location timezone or `/points` `properties.timeZone`; D3 says alerts use `/points` `timeZone`. Source precedence and conflict behavior are missing.
- **Minor — R2 line 125 vs R2 line 127/D3:** humidity is listed among unit-converted fields even though percentages remain independent, and the requirement does not give an explicit per-field mapping for cm versus m snowfall/snow depth (D6 clarifies snow depth only).
- **Minor — Terms line 83/R8 line 173 vs R6 line 156/D4:** alert `provider: "NWS"` is required somewhere, but the alert record field list does not include a top-level `provider`, and D4 does not state whether it exists only as `coverage.provider`.
- **Minor — R7 line 164 vs R5/D8:** R7 says both endpoints receive the same headers and timeouts, omitting the 2 MiB cap and overall 15s deadline; D8 applies those to both endpoints, while R5 covers `/points` separately. The shared-bound wording is inconsistent.
- **Minor — R4 line 140 vs R8 line 172:** R4 makes age null only for missing current time; R8 also makes it null for future current time. One consolidated rule is missing.
- **Minor — R10 line 188 output-size budget:** “≤4× v0.4.0; larger requires trimming/justification” is not a pass/fail acceptance criterion; who accepts the justification and what evidence is required are missing.
- **Minor — Open questions line 251:** states “None” while `requested_hours`, alert provider placement, alert timezone precedence, and `InvalidPoint` validation criteria remain unresolved above.

## Readability

- **Major — R6 line 158 (also D2 line 199):** one sentence holds sort keys, rank definitions, casefold rules, unknown-string handling, and missing-ID ordering, leaving the total order ambiguous.
- **Minor — R1 lines 114 and 119:** long bullets combine count semantics, malformed-core classification, short/empty-list behavior, and a test-change instruction.
- **Minor — R2 line 125:** long unit enumeration mixes field lists, raw metadata expectations, and percentage independence in one sentence.
- **Minor — R7 line 164:** one sentence combines both endpoint URLs, headers, per-request timeouts, overall deadline, response cap, and endpoint parity.
- **Minor — R8 line 174:** results, logs, error-envelope behavior, and test inspection details are packed into one requirement.
- **Minor — R9 line 179:** instruction-content requirements, status/coverage explanations, and stale-pattern assertions are one long sentence.
- **Minor — R10 line 188:** a single sentence carries exact serialization code, fixture comparison, byte budget, multi-alert and oversize cases, and the compact-format rejection.
- **Minor — Rollout line 247:** one paragraph combines operator egress, request-count claim, phase checks, PR flow, tagging, rollback, and AGENTS status.
- **Nit — Terms line 68:** the Coverage bullet nests endpoint syntax, status mapping, and timezone rules in one clause chain.
- **Nit — D1 line 195:** algorithm, malformed-core mapping, rejected alternatives, and notes pointer share one paragraph.
- **Nit — D2 line 199:** dense semicolon chain of outcomes would read better as a table.
- **Nit — R5 line 150:** error precedence and cache/non-cache behavior share one bullet.