---
title: Forecast timing, daily forecasts, alerts, units, and metadata
status: draft
created: 2026-12-22
updated: 2026-12-22
risk: rigorous
triggers: [architecture, public-contract]
design_review: { status: changes-requested, rounds: 1, last: 2026-12-22 }
approved: null
adr_review: null
---

# Forecast timing, daily forecasts, alerts, units, and metadata

## Summary

Implement issue #7 as the v0.5.0 contract. Expand the current two-tool catalog
(`get_hourly_weather`, `geocode_location`) to four by making `get_hourly_weather` return the
upcoming rolling hours in the resolved timezone, adding typed `get_daily_weather` (1–16 local
days), and adding a separate typed `get_weather_alerts` for official US NWS alerts with explicit
`success`, `unavailable`, and `unsupported` states so outages or uncovered locations are never an
all-clear. Both forecast tools add explicit metric/imperial/auto units, richer documented
Open-Meteo variables, offset-aware timestamps, provenance, and per-call correlation IDs; existing
field names remain and all four responses carry `request_id`. Tests stay offline, and the owner
keeps merge/tag work. Main risks are DST/fixed-offset semantics, alert misclassification, unit
metadata drift, log leakage, and stale instructions; frozen clocks, provider fakes, log tests, and
a recorded live smoke check cover them.

## Why

The v0.4.0 hourly tool requests `forecast_days=1` and slices the first 12 entries, so a morning
request returns mostly elapsed hours from midnight; it also lacks daily forecasts, official alerts,
imperial units, offset-aware instants, provenance, and correlation. A 2026-12-22 evaluation at
09:53 local received only 00:00–11:00 and could not obtain a five-day outlook or the active Flood
Watch from the MCP server. A forecast response without an alert field cannot justify "no alerts".
Verified live provider contracts are in [notes.md](notes.md).

## What changes

- Expand the catalog from two tools to four: fix rolling hourly selection, add bounded `hours`/
  `units`, add `get_daily_weather(location, days=7, units="metric")`, and add
  `get_weather_alerts(location)`.
- Use resolved-timezone instants, explicit metric/imperial/auto units with `unit_system`, and
  documented current/hourly Open-Meteo variables with numeric `weather_code`.
- Add offset-aware timestamps, UTC `retrieved_at`, current-condition age, provenance, and a
  per-call `request_id` in all four tool responses; document the timestamp format and nullable
  `weather` changes.
- Update tool instructions, docs/config/client/examples, version to 0.5.0, and offline tests.

### Non-goals

- International alerts, station observations, thunderstorm probability, arbitrary `start_time` or
  historical forecasts, voice formats, or a compact output format.
- Reopening the completed kit upgrade or changing HTTP auth/gateway behavior.
- Alert caching, polling, tags, merges, or publication (owner-owned).

## Terms

- **Horizon**: the requested rolling hourly count (`hours`, next local boundary onward) or daily
  count (`days`, starting today local date).
- **Unit system**: effective `metric` or `imperial` returned as `unit_system`.
- **Daily record**: one local date with native Open-Meteo aggregates; today may include earlier
  hours and daily code is the day's most severe forecast condition.
- **Alert status**: typed `success`, `unavailable`, or `unsupported`; only `success` with a list
  (empty allowed) supports "no active alerts".
- **Coverage**: NWS point support verified by `/points/{latitude},{longitude}` (comma-separated
  coordinates, no spaces) for alerts carried by `/alerts/active?point=latitude,longitude`.
  `coverage.supported` is true on `success`, false on `unsupported`, null when unverifiable.
- **Provenance**: source metadata for Open-Meteo model estimates/forecasts and NWS official alerts;
  no station, model-run, or observation identifiers are invented.
- **Correlation ID**: opaque per-call ID in all four structured results and correlated logs; no
  secrets or upstream error text.
- **Eager/dynamic discovery**: kit modes; eager lists the four tools directly (default per
  ADR-0001), dynamic exposes `search_tools`/`call_tool`/`get_instructions` which dispatch all four.
- **Error taxonomy**: kit structured codes (`invalid_arguments`, `tool_error`, `internal_error`);
  a `ToolError` without `__cause__` maps to `tool_error`, unexpected errors to `internal_error`.
- **Geocoding cache**: memory/Redis `LocationData` dicts for resolved coordinates/timezone/country;
  legacy entries lack `country_code` and remain readable.
- **Middleware**: FastMCP wrappers around tool calls; `WeatherMCPServer.create_middleware()` returns
  service middleware installed by the kit server.
- **Outbound guard**: `tests/conftest.py` autouse fixture patching module `ClientSession` bindings
  so tests fail on outbound HTTP; self-tested in `tests/test_outbound_guard.py`.
- **`mcp-service-kit`**: base server/CLI/config, output-schema validation, and error-envelope kit.

## Requirements

### R1 · Rolling hourly forecast uses upcoming local instants

`get_hourly_weather` returns the next requested local hours in the resolved timezone; malformed core provider structure fails and shorter value arrays yield nulls.
- **Given** frozen local 10:30 and `hours=12`, **when** hourly epochs include 10:00, **then** the response contains 11:00–22:00 with no elapsed periods.
- **Given** exactly 10:00, **when** `hours=12` is requested, **then** the horizon starts at 10:00; at 23:30 it crosses the next local date.
- **Given** fractional-offset or DST repeated/skipped hours, **when** epochs are serialized, **then** each has the correct IANA offset, stays ordered, and is never fabricated or duplicated.
- **Given** `hours` omitted or 1–48, **when** called, **then** accepted; invalid bounds/types are rejected; short value arrays yield nulls; missing/non-list `hourly.time` or `current` fails as malformed (replacing the old empty-forecast expectation).

### R2 · Units are explicit, validated, and exposed

Both forecast tools accept `units` in `metric`, `imperial`, or `auto`, default to metric, and report the effective `unit_system` with validated conversions.
- **Given** no `units`, **when** hourly or daily is called, **then** metric is used; explicit units convert temperature/feels-like, wind/gusts, precipitation/snowfall/snow-depth, and daily aggregates while codes/directions/percentages stay independent.
- **Given** `auto` and a US location, **when** called, **then** imperial is used; non-US or unknown country falls back to metric; location never selects units without `auto`.
- **Given** null measurements or invalid enum, **when** called, **then** nulls stay null with expected units; invalid units are rejected; unit-metadata mismatch fails as malformed provider data without relabeling.

### R3 · Daily forecasts are typed and chronological

`get_daily_weather(location, days=7, units="metric")` returns chronological local-day records with resolved location, coordinates, timezone, requested horizon, provenance, and nulls preserved.
- **Given** `days` 1–16 (default 7), **when** data is available, **then** records include local `date`, weather/code, min/max temperature and feels-like, max precipitation probability, total precipitation, max wind/gusts, dominant wind direction, sunrise/sunset, and max UV index.
- **Given** missing values, **when** serialized, **then** they stay null rather than zero/clear skies; invalid horizons/enums are rejected safely.
- **Given** provider fixed-offset daily data, **when** dates are labeled, **then** provider-intended dates are preserved; today's partial aggregate, longer-range uncertainty, precipitation-maximum meaning, and fixed-offset/DST limitations are documented.

### R4 · Current/hourly records expose documented weather variables

Current and hourly records include documented Open-Meteo variables while preserving existing field names and label semantics; nullable `weather`/`weather_code` and null wind direction replace old defaults.
- **Given** documented variables, **when** mapped, **then** records include `weather_code`, feels-like, humidity, wind direction degrees/cardinal, gusts, cloud cover, UV index (current and hourly), rain/showers/snowfall, hourly snow depth, and `is_day` when provided.
- **Given** missing values or unknown codes, **when** serialized, **then** measurements stay null, missing code yields null `weather_code`/`weather`, unknown non-null code yields the numeric code plus `Unknown (<code>)`, and missing direction yields null fields rather than `N`.
- **Given** precipitation fields, **when** presented, **then** provider rain/showers/snowfall and snow depth stay distinct from liquid-equivalent precipitation; no rain/snow/ice is inferred from total precipitation and temperature.

### R5 · Alert results expose verified availability status

`get_weather_alerts(location)` makes successful empty lookups distinguishable from unavailable and unsupported lookups, with `coverage` always present.
- **Given** NWS coverage succeeds, **when** alerts exist or are empty, **then** `status` is `success`, `alerts` is a list (possibly empty), and `coverage.supported` is true.
- **Given** timeout, HTTP/network failure, malformed or unverified coverage/alerts, **when** called, **then** `status` is `unavailable`, `alerts` is null, and `coverage.supported` is null; **given** no NWS point coverage, **then** `status` is `unsupported`, `alerts` is null, and `coverage.supported` is false.
- **Given** invalid location or geocoding failure, **when** called, **then** existing structured `tool_error` remains; alerts are separate from forecasts and never cached with geocoding.
- **Given** forecast responses, **when** inspected, **then** they contain no alert claim or derived official alert, and instructions forbid using them to justify "no alerts".

### R6 · Alert records preserve authority and ordering

Active alerts preserve authoritative fields, official wording, unknown classifications, and future-onset watches in deterministic order.
- **Given** polygon/non-polygon alerts, **when** mapped, **then** ID, event, severity, urgency, certainty, headline, description, instructions, area, status, message type, sent/effective/onset/ends/expires, sender name, and source URL/ID are preserved without truncation.
- **Given** a future-onset watch with `expires` distinct from `ends`, **when** returned, **then** it is retained and both times remain distinct; no end time is invented.
- **Given** unknown provider classifications or many alerts, **when** ordered, **then** values are not coerced, every alert is retained, and ordering sorts by severity rank (Extreme, Severe, Moderate, Minor, Unknown, other), urgency rank (Immediate, Expected, Future, Past, Unknown, other), then `id` and provider index.

### R7 · NWS alerts use documented coverage, headers, and failure semantics

The alert provider verifies NWS point coverage and calls NWS with documented headers and bounded timeouts without country-name shortcuts.
- **Given** alert lookup, **when** requests are sent, **then** `/points/{latitude},{longitude}` gates coverage and `/alerts/active?point=latitude,longitude` retrieves alerts with `User-Agent` (`WEATHER_NWS_USER_AGENT`, default `mcp-weather/0.5.0 (https://github.com/geosp/mcp-weather)`), `Accept: application/geo+json`, and total/connect timeouts 15s/5s.
- **Given** unsupported `/points` result, **when** classified, **then** status is `unsupported`; **given** network/timeout/5xx/malformed coverage or alerts, **then** status is `unavailable` and `alerts` is null, never a success/all-clear.
- **Given** any location, **when** coverage is decided, **then** it comes from NWS point support rather than country name; forecast-zone-only queries and forecast-code alert derivation are not used.

### R8 · Timestamps, provenance, and correlation are explicit

All four results expose unambiguous instants, provenance, and per-call correlation while preserving existing names and `timezone`.
- **Given** frozen clocks across timezones/DST/midnight/fractional offsets, **when** serialized, **then** instants use RFC 3339 with explicit offset or UTC `Z`, date-only daily values stay local ISO dates, and no constant offset is appended across DST.
- **Given** forecast and alert results, **when** inspected, **then** UTC `retrieved_at`, current model `time`, hourly valid times, alert sent/effective/onset/ends/expires, and `current_age_seconds` have distinct semantics; unknown/future age is null.
- **Given** results and logs, **when** a call completes, **then** provenance identifies Open-Meteo model estimate/forecast and NWS official alerts, `is_day` is included when provided, no station/model/generation IDs are invented, one per-call `request_id` appears in results and correlated logs, and logs contain no raw upstream body/secrets.

### R9 · Instructions and docs describe the four-tool safety contract

Model-visible instructions, docs, client/examples, and v0.5.0 release metadata describe the four-tool contract and safety semantics.
- **Given** hourly/daily/alert/geocoding/server instructions, **when** read by an agent, **then** they require `get_weather_alerts` for warnings, severe-weather/safety questions, and briefings making alert claims, explain status semantics, and forbid claiming safety solely from no returned alerts.
- **Given** documentation and examples, **when** inspected, **then** README, QUICKSTART, config reference, client/docs, examples, compose/Kubernetes README versions, and version 0.5.0 are updated; geocoding instructions document `request_id`; no stale docs patterns remain.
- **Given** eager and dynamic modes, **when** listing/calling tools, **then** eager exposes exactly the four tools, dynamic exposes `search_tools`/`call_tool`/`get_instructions` and can discover/call all four, and eager remains the default.

### R10 · Offline verification, live record, and delivery are complete

The repository verifies the contract offline and records live verification before delivery.
- **Given** the test suite, **when** it runs, **then** deterministic tests cover R1–R9, failure modes, log redaction/correlation, provider fixture paths, and updated outbound-guard bindings with no live dependency.
- **Given** the manual check, **when** recorded at `docs/demos/2026-12-22-forecast-alerts-units/README.md`, **then** it states Result, Machine, Versions, Who ran it, Commands, and Observations for rolling hourly, daily, units/auto, variables, timezone/offset/provenance/request ID, and NWS supported/unsupported/empty lookups; its output-size comparison records serialized `structuredContent` bytes for v0.4.0 vs new hourly `hours=12` (budget ≤4×) and a representative mapped alert payload, with no compact format.
- **Given** final delivery, **when** reviews/PR are recorded, **then** the profile implementation review runs, the issue-requested extra failure/scope lenses are recorded in `reviews.md` per `docs/reviews/README.md`, and a PR linked `Closes #7` is opened after owner confirmation with merge/tag/publication left to the owner.

## Decisions

### D1 · Use `forecast_hours` with client boundary selection and malformed-core errors

Request `forecast_hours=hours+1`, `timeformat=unixtime`, and resolved timezone; filter epochs from the next local boundary using an injected UTC clock and serialize with `zoneinfo`. Daily labels use request-time `utc_offset_seconds`; sunrise/sunset use IANA conversion. Core structures (`current`, `hourly.time` list of numeric epochs) must exist or fail `internal_error`; shorter per-value arrays yield nulls. Rejected: `forecast_days=1` slicing, naive local strings, `zoneinfo` daily labels. Details: notes.md#d1

### D2 · Separate the alert provider, encode status, and order deterministically

Add `WeatherAlertsService` reusing geocoding: verify `/points`, call `/alerts/active?point=`, return typed status with `coverage` (`supported` true/false/null) and null alerts on non-success; never cache alerts or let alert failure invalidate forecasts. Order by severity rank, urgency rank, then `id` and provider index, preserving unknown values. Rejected: derived alerts, geocoding-TTL caching, empty success, coercion to minor. Details: notes.md#d2

### D3 · Validate provider unit metadata and map canonical display units

Use shared units enum/profiles validating Open-Meteo unit metadata before mapping display units; `auto` is explicit and resolves via `country_code` (legacy country-name fallback) to US imperial or metric. Metadata mismatch is malformed provider data (`internal_error`), never relabeled. Rejected: blind relabeling, host conversion, implicit auto. Details: notes.md#d3

### D4 · Keep existing names and add typed fields additively

Preserve existing JSON names/shapes and add typed fields (`unit_system` fields, `request_id` in all four responses, `weather_code`, `is_day`, current/hourly `uv_index`, provenance, alert/coverage models); missing `weather`/`weather_code`/wind direction become null (documented nullable schema change), timestamps gain offsets. Rejected: renaming fields or raw provider arrays. Details: notes.md#d4

### D5 · Correlate with middleware, sanitize logs, and verify log behavior

Add UUID per-call middleware via `WeatherMCPServer.create_middleware()`, reuse it for nested dynamic calls, and fallback in direct service calls; include ID in results and log helpers, remove existing raw upstream-body logging from forecast/geocoding/alert providers, and test redaction/correlation with `caplog`. Rejected: client-controlled MCP request IDs only, raw-body logs. Details: notes.md#d5

### D6 · Map documented Open-Meteo variables into shared typed components

Request only documented variables from R3–R4, map to shared models including `WindDirection` and nullable missing values, keep `wind_speed`/`weather`, and use provider rain/showers/snowfall and snow-depth components. Rejected: precipitation-type inference from total precipitation/temperature, duplicate aliases. Details: notes.md#d6

### D7 · Set input bounds/enums at the tool signature and classify failures consistently

Use `Annotated` bounds and `Literal` choices so FastMCP emits `invalid_arguments`; keep location as `ToolError("Invalid location")`; keep forecast provider failures as fixed `ToolError`/`from None` and malformed forecasts as `internal_error`; alert provider failures/malformed data return typed `unavailable` (deliberate ADR-0002 extension recorded in the decision log). Rejected: mixed bounds `ToolError`, raising `ToolError` for alert outages. Details: notes.md#d7

### D8 · Use NWS point coverage, documented headers, versioned release, and owner-only delivery

Configure NWS URLs and `WEATHER_NWS_USER_AGENT` (default `mcp-weather/0.5.0 (https://github.com/geosp/mcp-weather)`), send `Accept: application/geo+json`, use total/connect timeouts 15s/5s, bump to 0.5.0 with docs/examples, and deliver one PR linked `Closes #7`; merge/tag/publication stay owner-only. Rejected: country-name checks, forecast-zone-only queries, unversioned delivery. Details: notes.md#d8

## Assumptions

- Additive fields and offset-aware timestamp strings are acceptable; nullable `weather`/`weather_code` and null wind direction are documented schema changes; existing field names remain.
- `request_id` is added to all four tool responses (including geocoding) and correlated logs; exact-field tests update.
- `LocationData` gains optional `country_code` populated by geocoding, validated through `LocationInfo`, with legacy entries falling back to country-name normalization then metric.
- NWS `/points` 400/404 invalid point means `unsupported`; transport/5xx/timeout/malformed means `unavailable`; alerts are always fetched fresh.
- ADR-0001 remains in force for eager discovery though its context describes two tools; accepted ADRs are not edited; ADR review at close may add a four-tool note. Alert availability deliberately extends ADR-0002.
- Live weather/alert presence is not asserted; 2026-12-22 live probes are in notes d1/d2.

## Risks

- DST/fixed-offset drift → frozen-clock tests and documented limitation.
- Alert outage/unknown geography misread as no alerts → separate service, typed status/null fixtures, instruction tests.
- Unit metadata drift/relabeling → validation and metric/imperial/mismatch tests.
- Payload growth → bounded variables, hourly size budget ≤4× v0.4.0, representative alert payload record.
- Correlation/error leakage → UUID only, raw-body log removal, `caplog` redaction tests.
- Network-reaching/flaky tests → extend outbound guard to alert modules and provider fakes.
- Docs/instructions/version drift → doc-scan/version/lock tests and clean-checkout checks.

## Rollout & rollback

No data/cache migration: geocoding entries stay compatible (optional `country_code`); alerts are not cached. All phases go on the issue feature branch and open a PR linked `Closes #7`; the owner merges behind `ci-ok`, tags `v0.5.0`, and lets Docker publish. Release examples may reference `v0.5.0` before tagging; operators should not pin until tagged. Rollback reverts the PR merge through a PR behind `ci-ok` and restores deployment refs; no data rollback. Update `AGENTS.md` status on close.

## Open questions

- None

## Impact

- Packages / directories: `mcp_weather/` (config, server, services, `shared/`, `features/{hourly_weather,daily_weather,weather_alerts,geocoding}/`), `tests/`, `tools/`, `docs/plans/`, `docs/demos/`, `docs/reviews/`, `README.md`, `QUICKSTART.md`, `AGENTS.md`, `pyproject.toml`, `uv.lock`, `compose.yaml`, example READMEs.
- Data: geocoding cache adds optional `country_code`; no alert cache or migration.
- Jobs / APIs: four MCP tools; Open-Meteo forecast/geocoding; NWS `/points` and `/alerts/active`; `WEATHER_NWS_*` config; no background jobs.

## Links

- [Issue #7](https://github.com/geosp/mcp-weather/issues/7) — forecast timing, daily forecasts, official alerts, units, timestamps, provenance, and tracing.
- [Open-Meteo forecast docs](https://open-meteo.com/en/docs) — hourly/daily parameters, units, `timeformat`, and DST/daily aggregation limitations.
- [NWS API docs](https://www.weather.gov/documentation/services-web-api) and [geolocation guide](https://www.weather.gov/media/documentation/docs/NWS_Geolocation.pdf) — points/active alerts and county/zone point coverage.
- [notes.md](notes.md) — live provider probes and decision mechanics.
- [docs/reviews/README.md](../../reviews/README.md) — review rules and manual check format.
- [ADR-0001](../../adrs/0001-eager-tool-discovery-default.md) — eager discovery default, kept for four tools.
- [ADR-0002](../../adrs/0002-typed-tool-outputs-and-structured-errors.md) — typed-output/error contract extended here.

## Phases

| Phase | Title | Status | Tasks |
| --- | --- | --- | --- |
| 01 | Shared foundations and rolling hourly forecast | draft | 0/5 |
| 02 | Daily forecasts | draft | 0/4 |
| 03 | Authoritative NWS weather alerts | draft | 0/4 |
| 04 | Docs, release, live verification, and final review | draft | 0/4 |

## Decision log

- 2026-12-22 · Design review round 1 fixes: clarified catalog expansion from two to four tools, alert ordering/status/coverage semantics, nullable missing-value behavior, raw-log removal/correlation tests, phase `delivers`, eager vs dynamic catalog contract, and live-check/output-size record details.
- 2026-12-22 · D7: alert provider failures/malformed responses return typed `unavailable` with null alerts, deliberately extending ADR-0002's fixed `ToolError` provider-failure rule; forecast/geocoding provider failures keep the existing taxonomy.
