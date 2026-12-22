---
title: Forecast timing, daily forecasts, alerts, units, and metadata
status: draft
created: 2026-12-22
updated: 2026-12-22
risk: rigorous
triggers: [architecture, public-contract]
design_review: { status: none, rounds: 0, last: null }
approved: null
adr_review: null
---

# Forecast timing, daily forecasts, alerts, units, and metadata

## Summary

Implement issue #7 as the v0.5.0 contract. `get_hourly_weather` returns the upcoming rolling hours
in the resolved timezone instead of a midnight-based slice. Both forecast tools add explicit
metric/imperial/auto units, richer documented Open-Meteo variables, offset-aware timestamps,
provenance, and a per-call correlation ID. A typed `get_daily_weather` returns 1–16 chronological
local days, and a separate typed `get_weather_alerts` queries official US NWS alerts with
`success`, `unavailable`, and `unsupported` states so outages or unsupported locations are never
an all-clear. The catalog stays four tools, existing field names remain, tests stay offline, and
merge/tag work stays owner-only. Main risks are DST/fixed-offset timestamp semantics, alert
misclassification, unit metadata drift, and stale instructions; frozen clocks, provider fakes, and
a recorded live smoke check cover them.

## Why

The v0.4.0 hourly tool requests `forecast_days=1` and slices the first 12 entries, so a morning
request returns mostly elapsed midnight hours; it also lacks daily forecasts, official alerts,
imperial units, offset-aware instants, provenance, and correlation. A 2026-12-22 evaluation at
09:53 local received only 00:00–11:00 and could not obtain a five-day outlook or the active Flood
Watch from the MCP server. A forecast response without an alert field cannot justify "no alerts".
Verified provider contracts are in [notes.md](notes.md).

## What changes

- Fix rolling hourly selection, add bounded `hours`, and use resolved-timezone instants.
- Add `get_daily_weather(location, days=7, units="metric")`.
- Add `get_weather_alerts(location)` using US NWS point coverage and active-alert retrieval.
- Add `units` (`metric`, `imperial`, `auto`) to both forecast tools; `auto` is explicit opt-in and
  results expose effective `unit_system`.
- Add documented current/hourly Open-Meteo variables and numeric `weather_code`.
- Add offset-aware timestamps, UTC `retrieved_at`, current age, provenance, and per-call
  `request_id`; document timestamp format change.
- Update instructions, docs/config/client/examples, version to 0.5.0, and tests.

### Non-goals

- International alerts, station observations, thunderstorm probability, arbitrary `start_time`/
  historical forecasts, voice formats, or a compact output format.
- Reopening the completed kit upgrade or changing HTTP auth/gateway behavior.
- Alert caching, polling, tags, merges, or publication (owner-owned).

## Terms

- **Rolling horizon**: next requested local hourly timestamps from the next boundary (current
  boundary when exactly on the hour), including across midnight.
- **Unit system**: effective `metric` or `imperial` returned as `unit_system`.
- **Daily record**: one local date with native Open-Meteo aggregates; today may include earlier
  hours and daily code is the day's most severe forecast condition.
- **Alert status**: typed `success`, `unavailable`, or `unsupported`; only `success` with a list
  (empty allowed) supports "no active alerts".
- **Coverage**: NWS point support verified by `/points/{lat},{lon}` for active alerts carried by
  `/alerts/active?point=`.
- **Provenance**: source metadata for Open-Meteo model estimates/forecasts and NWS official alerts;
  no station, model-run, or observation identifiers are invented.
- **Correlation ID**: opaque per-call ID in structured results and logs; no secrets/upstream errors.

## Requirements

### R1 · Rolling hourly forecast uses upcoming local instants

`get_hourly_weather` returns the next requested local hours in the resolved timezone; no historical selector is exposed.
- **Given** frozen local 10:30 and `hours=12`, **when** hourly epochs include 10:00, **then** the response contains 11:00–22:00 with no elapsed periods.
- **Given** exactly 10:00, **when** `hours=12` is requested, **then** the horizon starts at 10:00; given 23:30 it crosses the next local date.
- **Given** fractional-offset or DST repeated/skipped hours, **when** epochs are serialized, **then** each has the correct IANA offset, stays ordered, and is never fabricated or duplicated.
- **Given** `hours` omitted or 1–48, **when** called, **then** accepted; invalid bounds/types are rejected, short arrays yield nulls, and malformed core data fails.

### R2 · Units are explicit, validated, and exposed

Both forecast tools accept `units` in `metric`, `imperial`, or `auto`, default to metric, and report the effective `unit_system`.
- **Given** no `units`, **when** hourly or daily is called, **then** metric is used.
- **Given** explicit units or `auto`, **when** called, **then** temperature/feels-like, wind/gusts, precipitation/snowfall/snow-depth, and daily aggregates use matching units; codes/directions/percentages stay independent.
- **Given** `auto` and a US location, **when** called, **then** imperial is used; non-US or unknown country falls back to metric; location never selects units without `auto`.
- **Given** null measurements, **when** serialized, **then** values stay null with expected units; metadata mismatch or invalid enum fails safely without relabeling.

### R3 · Daily forecasts are typed and chronological

`get_daily_weather(location, days=7, units="metric")` returns chronological local-day records with resolved location, coordinates, timezone, horizon, provenance, and nulls preserved.
- **Given** `days` 1–16 (default 7), **when** data is available, **then** records include local `date`, weather/code, min/max temperature and feels-like, max precipitation probability, total precipitation, max wind/gusts, dominant wind direction, sunrise/sunset, and max UV index.
- **Given** missing values, **when** serialized, **then** they stay null rather than zero/clear skies; invalid horizons/enums are rejected safely.
- **Given** provider fixed-offset daily data, **when** dates are labeled, **then** provider-intended dates are preserved; today's partial aggregate and the fixed-offset/DST limitation are documented, and precipitation probability maximum is labeled accurately.

### R4 · Current/hourly records expose documented weather variables

Current and hourly records include documented Open-Meteo variables while preserving existing names, labels, and null/missing semantics.
- **Given** documented variables, **when** mapped, **then** records include `weather_code`, feels-like, humidity, wind direction degrees/cardinal, gusts, cloud cover, UV index, rain/showers/snowfall, hourly snow depth, and `is_day` when provided.
- **Given** missing values or unknown codes, **when** serialized, **then** measurements stay null and labels remain unknown rather than clear skies or official warnings.
- **Given** precipitation fields, **when** presented, **then** provider rain/showers/snowfall and snow depth stay distinct from liquid-equivalent precipitation; no rain/snow/ice is inferred from total precipitation and temperature.

### R5 · Alert results expose verified availability status

`get_weather_alerts(location)` makes successful empty lookups distinguishable from unavailable and unsupported lookups.
- **Given** NWS coverage succeeds, **when** alerts exist or are empty, **then** `status` is `success` and `alerts` is a list (possibly empty).
- **Given** timeout, HTTP/network failure, malformed or unverified response, **when** called, **then** `status` is `unavailable` and `alerts` is null; **given** no NWS coverage, **then** `status` is `unsupported` and `alerts` is null.
- **Given** invalid location or geocoding failure, **when** called, **then** existing structured `tool_error` remains; alerts are separate from forecasts and never cached with geocoding.
- **Given** forecast responses, **when** inspected, **then** they contain no alert claim or derived official alert, and instructions forbid using them to justify "no alerts".

### R6 · Alert records preserve authority and ordering

Active alerts preserve authoritative fields, official wording, unknown classifications, and future-onset watches in deterministic order.
- **Given** polygon/non-polygon alerts, **when** mapped, **then** ID, event, severity, urgency, certainty, headline, description, instructions, area, status, message type, sent/effective/onset/ends/expires, sender name, and source URL/ID are preserved without truncation.
- **Given** a future-onset watch with `expires` distinct from `ends`, **when** returned, **then** it is retained and both times remain distinct; no end time is invented.
- **Given** unknown provider classifications or many alerts, **when** ordered, **then** values are not coerced, every alert is retained, and deterministic severity/urgency ordering applies.

### R7 · NWS alerts use documented coverage, headers, and failure semantics

The alert provider verifies NWS point coverage and calls NWS with documented headers and bounded timeouts without country-name shortcuts.
- **Given** alert lookup, **when** requests are sent, **then** `/points/{lat},{lon}` gates coverage/metadata and `/alerts/active?point=LAT,LON` retrieves active alerts with configurable `User-Agent`, `Accept: application/geo+json`, and bounded timeouts.
- **Given** unsupported `/points` result, **when** classified, **then** status is `unsupported`; **given** network/timeout/5xx/malformed coverage or alerts, **then** status is `unavailable` or typed failure without all-clear.
- **Given** any location, **when** coverage is decided, **then** it comes from NWS point support rather than country name; forecast-zone-only queries and forecast-code alert derivation are not used.

### R8 · Timestamps, provenance, and correlation are explicit

Results expose unambiguous instants, provenance, and per-call correlation while preserving existing field names and `timezone`.
- **Given** frozen clocks across timezones/DST/midnight/fractional offsets, **when** serialized, **then** instants use RFC 3339 with explicit offset or UTC `Z`, date-only daily values stay local ISO dates, and no constant offset is appended across DST.
- **Given** forecast and alert results, **when** inspected, **then** UTC `retrieved_at`, current model `time`, hourly valid times, alert sent/effective/onset/ends/expires, and `current_age_seconds` have distinct semantics; unknown/future age is null.
- **Given** results and logs, **when** a call completes, **then** provenance identifies Open-Meteo model estimate/forecast and NWS official alerts, `is_day` is included when provided, no station/model/generation IDs are invented, one per-call `request_id` correlates result/logs, and no secret/raw upstream text leaks.

### R9 · Instructions, docs, release, and live verification cover the contract

Model-visible instructions, docs, client/examples, and release metadata describe the four-tool v0.5.0 contract and safety semantics, with offline tests plus a recorded live smoke check.
- **Given** hourly/daily/alert/server instructions, **when** read by an agent, **then** they require `get_weather_alerts` for warnings, severe-weather/safety questions, and briefings making alert claims, explain status semantics, and forbid claiming safety solely from no returned alerts.
- **Given** eager and dynamic modes, **when** listing tools, **then** the catalog exposes exactly `geocode_location`, `get_hourly_weather`, `get_daily_weather`, and `get_weather_alerts`, with eager default and dynamic opt-in preserved.
- **Given** the repository, **when** checks run, **then** offline tests cover the contract/failure modes, docs/config/client/examples and version 0.5.0 are updated, and a recorded live smoke check plus bounded output-size comparison against v0.4.0 (`hours=12`) exists with no live data in deterministic tests.

## Decisions

### D1 · Use `forecast_hours` with client boundary selection and IANA serialization

Request `forecast_hours=hours+1`, `timeformat=unixtime`, and resolved timezone; filter epochs from
the next local boundary using an injected UTC clock, serialize with `zoneinfo`. Daily date labels
use request-time `utc_offset_seconds`; sunrise/sunset use IANA conversion; document fixed-offset
limits. Rejected: `forecast_days=1` slicing, naive local strings, recomputing daily dates in
`zoneinfo`. Details: notes.md#d1

### D2 · Separate the alert provider and encode availability explicitly

Add `WeatherAlertsService` reusing geocoding, verifying `/points`, calling
`/alerts/active?point=`, returning typed status with null alerts on non-success; never cache alerts
or let alert failure invalidate forecasts. Rejected: deriving alerts from forecast codes, caching
alerts with geocoding TTL, empty-success for failures. Details: notes.md#d2

### D3 · Validate provider unit metadata and map canonical display units

Use shared units enum/profiles validating Open-Meteo metadata before mapping display units; `auto`
is explicit and resolves via `country_code` (legacy country-name fallback) to US imperial or metric
fallback. Rejected: blind relabeling, host-side conversion, implicit location-based units.
Details: notes.md#d3

### D4 · Keep existing names and add typed fields additively

Preserve existing JSON names/shapes and add typed fields (`unit_system`, `requested_days`,
`retrieved_at`, `request_id`, `weather_code`, `is_day`, provenance, alert/coverage models);
timestamp strings gain offsets (documented change). Rejected: renaming existing fields or returning
raw provider arrays. Details: notes.md#d4

### D5 · Correlate calls with FastMCP middleware plus ContextVar fallback

Add per-call UUID middleware via `WeatherMCPServer.create_middleware()`, reuse ID for nested proxy
calls, and fallback in direct service calls; include ID in results and correlated logs without raw
upstream errors. Rejected: client-controlled MCP request IDs as the only key and no correlation.
Details: notes.md#d5

### D6 · Map documented Open-Meteo variables into shared typed components

Request only documented variables from R3–R4, map to shared models (including shared wind
direction), keep `wind_speed`/`weather`, add numeric `weather_code`, preserve nulls, and use
provider precipitation/snow-depth components. Rejected: precipitation-type inference from total
precipitation/temperature, raw hourly arrays, duplicate aliases. Details: notes.md#d6

### D7 · Set bounds/enums at the tool signature and classify failures consistently

Use `Annotated` bounds and `Literal` choices so FastMCP emits `invalid_arguments`; keep location as
`ToolError("Invalid location")`; keep forecast provider failures fixed `ToolError` and malformed
forecasts `internal_error`, while alert outages/malformed responses become typed `unavailable`.
Rejected: mixed `ToolError` bounds and raising `ToolError` for alert outages. Details: notes.md#d7

### D8 · Use NWS point coverage, documented headers, release version, and owner-only delivery

Configure NWS URLs/`WEATHER_NWS_USER_AGENT`, send `Accept: application/geo+json`, use bounded
timeouts, bump to 0.5.0 with docs/examples, and deliver one PR linked `Closes #7`; merge/tag/publication
stay owner-only. Rejected: country-name checks, forecast-zone-only queries, unversioned delivery.
Details: notes.md#d8

## Assumptions

- Additive response fields and offset-aware timestamp strings are acceptable; the format change is
  documented and existing field names remain.
- `request_id` is added to all four tool responses (including geocoding); exact-field tests update.
- `LocationData` gains optional `country_code`; legacy cache entries fall back to country-name
  normalization, then metric.
- NWS `/points` 400/404 invalid point means `unsupported`; transport/5xx/other/timeout/malformed
  means `unavailable`; alerts are always fetched fresh.
- Live weather/alert presence is not asserted; 2026-12-22 live probes are in notes d1/d2.

## Risks

- DST/fixed-offset drift → frozen-clock tests and documented limitation.
- Alert outage/unknown geography misread as no alerts → separate service, typed status/null
  fixtures, instruction tests.
- Unit metadata drift or relabeling → metadata validation and metric/imperial/null tests.
- Payload growth → bounded variables and output-size comparison, no compact format.
- Correlation/error leakage → UUID only, redaction tests, existing fixed error taxonomy.
- Network-reaching/flaky tests → extend outbound guard to alert service and provider fakes.
- Docs/instructions/version drift → doc-scan/version/lock tests and clean-checkout checks.

## Rollout & rollback

No data/cache migration: geocoding entries stay compatible with optional `country_code`; alerts are
not cached. All phases go on the issue feature branch and open a PR linked `Closes #7`; the owner
merges behind `ci-ok`, tags `v0.5.0`, and lets Docker publish. Release examples may reference
`v0.5.0` before the tag exists; operators should not pin until tagged. Rollback reverts the PR merge
through a PR behind `ci-ok` and restores any deployment refs; no data rollback. Update `AGENTS.md`
status on close.

## Open questions

- None

## Impact

- Packages / directories: `mcp_weather/` (config, server, services, `shared/`,
  `features/{hourly_weather,daily_weather,weather_alerts,geocoding}/`), `tests/`, `tools/`,
  `docs/plans/`, `docs/demos/`, `docs/reviews/`, `README.md`, `QUICKSTART.md`, `AGENTS.md`,
  `pyproject.toml`, `uv.lock`, `compose.yaml`, example READMEs.
- Data: geocoding cache adds optional `country_code`; no alert cache or migration.
- Jobs / APIs: four MCP tools; Open-Meteo forecast/geocoding; NWS `/points` and `/alerts/active`;
  `WEATHER_NWS_*` config; no background jobs.

## Links

- [Issue #7](https://github.com/geosp/mcp-weather/issues/7) — forecast timing, daily forecasts,
  official alerts, units, timestamps, provenance, and tracing.
- [Open-Meteo forecast docs](https://open-meteo.com/en/docs) — parameters, units, `timeformat`, and
  DST/daily aggregation limitations.
- [NWS API docs](https://www.weather.gov/documentation/services-web-api) and
  [geolocation guide](https://www.weather.gov/media/documentation/docs/NWS_Geolocation.pdf) —
  points/active alerts and county/zone point coverage.
- [notes.md](notes.md) — live provider probes and decision mechanics.
- [docs/reviews/README.md](../../reviews/README.md) — review rules and manual check format.
- [ADR-0002](../../adrs/0002-typed-tool-outputs-and-structured-errors.md) — typed-output/error
  contract extended here.

## Phases

| Phase | Title | Status | Tasks |
| --- | --- | --- | --- |
| 01 | Shared foundations and rolling hourly forecast | draft | 0/5 |
| 02 | Daily forecasts | draft | 0/4 |
| 03 | Authoritative NWS weather alerts | draft | 0/4 |
| 04 | Docs, release, live verification, and final review | draft | 0/4 |

## Decision log

- None.
