---
title: Forecast timing, daily forecasts, alerts, units, and metadata
status: draft
created: 2026-12-22
updated: 2026-12-22
risk: rigorous
triggers: [architecture, public-contract]
design_review: { status: changes-requested, rounds: 2, last: 2026-12-22 }
approved: null
adr_review: null
---

# Forecast timing, daily forecasts, alerts, units, and metadata

## Summary

Implement issue #7 as the v0.5.0 contract. Expand the current two-tool catalog
(`get_hourly_weather`, `geocode_location`) to four: rolling `get_hourly_weather` (default
`hours=12`) in the resolved timezone, typed `get_daily_weather` (1–16 local days), and separate
typed `get_weather_alerts` with explicit status/coverage so outages or uncovered locations are
never an all-clear. Both forecast tools gain explicit metric/imperial/auto units, richer
Open-Meteo variables, offset-aware timestamps, and provenance; all four successful results carry
per-call `request_id`. Existing field names remain, while `weather`/`weather_code`/wind direction
and missing current time become nullable and timestamps gain offsets (documented schema changes).
Tests stay offline; owner keeps merge/tag/publication. Main risks are DST/fixed-offset boundary
handling, alert status/ordering, unit metadata drift, payload growth, log leakage, and stale
instructions; frozen clocks, provider fakes, unit/doc checks, log tests, size budgets, and a live
record cover them.

## Why

The v0.4.0 hourly tool requests `forecast_days=1` and slices the first 12 entries, so a morning
request returns mostly elapsed hours from midnight; it also lacks daily forecasts, official alerts,
imperial units, offset-aware instants, provenance, and correlation. A 2026-12-22 evaluation at
09:53 local received only 00:00–11:00 and could not obtain a five-day outlook or the active Flood
Watch from the MCP server. A forecast response without an alert field cannot justify "no alerts".
Verified live provider contracts are in [notes.md](notes.md).

## What changes

- Expand the catalog from two tools to four: fix rolling hourly selection, add bounded `hours`
  (default 12)/`units`, add `get_daily_weather(location, days=7, units="metric")`, and add
  `get_weather_alerts(location)`.
- Use resolved-timezone instants, explicit metric/imperial units with `unit_system`, and documented
  current/hourly Open-Meteo variables with numeric `weather_code`.
- Add offset-aware timestamps, UTC `retrieved_at`, current-condition age, provenance, and per-call
  `request_id` in all four successful results; document nullable-`weather` and timestamp changes.
- Update instructions, docs/config/client/examples, version to 0.5.0, and offline tests.

### Non-goals

- International alerts, station observations, thunderstorm probability, arbitrary `start_time` or
  historical forecasts, voice formats, or a compact output format.
- Reopening the completed kit upgrade or changing HTTP auth/gateway behavior.
- Alert caching, polling, tags, merges, or publication (owner-owned).

## Terms

- **Horizon**: requested rolling hourly count (`hours`, default 12, next local boundary onward) or
  daily count (`days`, default 7, starting today local date).
- **Unit system**: effective `metric` or `imperial` returned as `unit_system`.
- **Daily record**: one local date with native Open-Meteo aggregates; today may include earlier
  hours and daily code is the day's most severe forecast condition.
- **Alert status**: typed `success`, `unavailable`, or `unsupported`; only `success` with a list
  (empty allowed) supports "no active alerts".
- **Coverage**: verified NWS point support from `/points/{latitude},{longitude}` (comma-separated,
  no spaces) for alerts at `/alerts/active?point=latitude,longitude`; `coverage.supported` is true
  when `/points` verified support (even if alerts retrieval later fails), false only for a valid
  NWS invalid-point response, and null when `/points` could not be verified.
- **Provenance**: top-level non-null source strings `current_source`/`forecast_source` (fixed model
  labels) and alert `provider`/`coverage`; no station, model-run, or observation IDs are invented.
- **Correlation ID**: opaque per-call ID in all four successful structured results and correlated
  logs; error envelopes stay unchanged and omit it.
- **Eager/dynamic discovery**: kit modes; eager lists the four tools directly (default per
  ADR-0001), dynamic exposes `search_tools`/`call_tool`/`get_instructions` and dispatches all four.
- **Error taxonomy**: kit structured codes (`invalid_arguments`, `tool_error`, `internal_error`);
  a `ToolError` without cause maps to `tool_error`, unexpected errors to `internal_error`.
- **`LocationInfo`**: shared validated Pydantic model in `mcp_weather/shared/models.py`; complete
  `LocationData` records validate through it before cache reads/writes.
- **Geocoding cache**: memory/Redis `LocationData` dicts for resolved coordinates/timezone/country;
  legacy entries may lack `country_code`/timezone ("auto") and remain readable.
- **Middleware**: FastMCP wrappers around tool calls; `WeatherMCPServer.create_middleware()` returns
  service middleware installed by the kit server.
- **Outbound guard**: `tests/conftest.py` autouse fixture patching module `ClientSession` bindings
  so tests fail on outbound HTTP; self-tested in `tests/test_outbound_guard.py`.
- **Review profile/lenses**: `docs/reviews/README.md` `small` profile runs contract lens in
  implementation review; issue-requested failure/scope lenses are recorded as owner request and
  saved reports gate done.
- **ADR review**: accepted `docs/adrs/` decisions are never edited; at plan close, new ADRs may
  supersede them and are reviewed/logged.
- **`mcp-service-kit`**: base server/CLI/config, output-schema validation, and error-envelope kit.

## Requirements

### R1 · Rolling hourly forecast returns upcoming local instants

`get_hourly_weather` returns the next requested local hours (default `hours=12`) in the resolved timezone; malformed core provider structure fails, shorter value arrays yield nulls.
- **Given** frozen local 10:30 and `hours=12`, **when** hourly epochs include 10:00, **then** the response contains 11:00–22:00 with no elapsed periods.
- **Given** exactly 10:00, **when** `hours=12` is requested, **then** the horizon starts at 10:00; at 23:30 it crosses the next local date.
- **Given** a fractional offset, spring-forward skipped hour, or fall-back repeated hour, **when** serialized, **then** the boundary is the smallest absolute local-hour instant at or after now, each timestamp has its correct IANA offset, order/count are exact, and nothing is fabricated or duplicated.
- **Given** `hours` omitted or 1–48, **when** called, **then** it defaults to 12/accepted; invalid bounds/types are rejected; shorter value arrays yield nulls; missing/non-object `current` or missing/non-list `hourly.time` fails as malformed; a valid short/empty `hourly.time` returns fewer/zero entries without fabricating (old empty-forecast `{}` test becomes malformed).

### R2 · Units are explicit, validated, and exposed

Both forecast tools accept `units` in `metric`, `imperial`, or `auto`, default to metric, and report the effective `unit_system` using validated canonical display units without rounding provider floats.
- **Given** no `units`, **when** hourly or daily is called, **then** metric is used; explicit units map °C/km/h/mm/cm/m vs °F/mph/in/in/ft, validate raw provider metadata (°C/°F, km/h/mp/h, mm/inch, cm/inch, m/ft), keep codes/directions/percentages independent, and do not round values.
- **Given** `auto` and a US location, **when** called, **then** imperial is used; non-US or unknown country uses metric; legacy country-name US fallback uses imperial; location alone never selects units without `auto`.
- **Given** null measurements, invalid enum, or metadata mismatch, **when** called, **then** nulls stay null with expected units; invalid units are rejected; mismatch fails as malformed provider data (`internal_error`) without relabeling.

### R3 · Daily forecasts are typed and chronological

`get_daily_weather(location, days=7, units="metric")` returns chronological local-day records; date labels use provider fixed offset while sunrise/sunset use IANA conversion.
- **Given** `days` 1–16 (default 7), **when** data is available, **then** records include local `date`, weather/code, min/max temperature and feels-like, max precipitation probability, total precipitation, max wind/gusts, dominant wind direction, sunrise/sunset, and max UV index.
- **Given** missing values, invalid horizons/enums, or malformed/short daily data, **when** serialized, **then** values stay null (never zero/clear skies), bad inputs are rejected safely, and provider fixed-offset daily windows are documented with the DST limitation.

### R4 · Current/hourly records expose documented weather variables

Current and hourly records include documented Open-Meteo variables while preserving existing field names and label semantics; nullable `weather`/`weather_code`/direction and missing `current.time` replace old defaults.
- **Given** documented variables, **when** mapped, **then** records include `weather_code`, feels-like, humidity, wind direction (degrees/cardinal), gusts, cloud cover, UV index (current and hourly), rain/showers/snowfall, hourly snow depth, and `is_day` when provided.
- **Given** missing values or unknown codes, **when** serialized, **then** measurements stay null, missing code yields null `weather_code`/`weather`, unknown non-null code yields `Unknown (<code>)`, missing direction yields null fields (never `N`), and missing current time yields null `time`/`current_age_seconds` (wrong-type time is malformed).
- **Given** precipitation fields, **when** presented, **then** provider rain/showers/snowfall and snow depth stay distinct from liquid-equivalent precipitation; no rain/snow/ice is inferred from total precipitation and temperature.

### R5 · Alert results expose verified availability status

`get_weather_alerts(location)` distinguishes successful empty lookups from unavailable and unsupported lookups, with `coverage` always present.
- **Given** NWS `/points` verifies support and `/alerts/active` returns alerts or an empty list, **when** called, **then** `status` is `success`, `alerts` is a list (possibly empty), and `coverage.supported` is true.
- **Given** `/points` verifies support then `/alerts/active` times out, errors, is malformed, or exceeds the response cap, **when** called, **then** `status` is `unavailable`, `alerts` is null, and `coverage.supported` remains true; if `/points` itself times out/errors/is malformed, `status` is `unavailable` and `coverage.supported` is null; `/points` valid invalid-point Problem Details gives `status`/coverage false `unsupported`.
- **Given** invalid location or geocoding failure, **when** called, **then** existing structured `tool_error` remains; alerts are separate from forecasts, never use the geocoding cache TTL, and repeat calls hit the provider again with cache unchanged.
- **Given** forecast responses, **when** inspected, **then** they contain no alert claim or derived official alert, and instructions forbid using them to justify "no alerts".

### R6 · Alert records preserve authority and ordering

Active alerts preserve authoritative fields, official wording, unknown classifications, and future-onset watches in deterministic order.
- **Given** polygon/non-polygon alerts, **when** mapped, **then** ID, event, severity, urgency, certainty, headline, description, instructions, area, status, message type, sent/effective/onset/ends/expires, sender name, and source URL/ID are preserved without truncation; mapping keeps both `source_url` (`web`) and `source_id` (`@id`/feature id) when present.
- **Given** a future-onset watch with `expires` distinct from `ends`, **when** returned, **then** it is retained and both times remain distinct; no end time is invented.
- **Given** unknown/missing classifications or many alerts, **when** ordered, **then** all retained alerts are sorted by severity rank, urgency rank, then `id` and provider index (missing/null/empty/"unknown"/case variants rank as Unknown, other strings after known casefold; output preserves originals), and an oversized upstream response fails `unavailable` rather than truncating.

### R7 · NWS alerts use documented coverage, headers, failure semantics, and bounds

The alert provider verifies NWS point coverage and calls both NWS endpoints with documented headers, overall bounds, and strict failure classification.
- **Given** alert lookup, **when** requests are sent, **then** `/points/{latitude},{longitude}` gates coverage and `/alerts/active?point=latitude,longitude` retrieves alerts with `User-Agent` (`WEATHER_NWS_USER_AGENT`), `Accept: application/geo+json`, per-request total/connect timeouts 10s/5s and one overall 15s deadline; both endpoints receive the same headers/timeouts.
- **Given** `/points` returns 400/404, **when** body is NWS Problem Details `InvalidPoint`/unsupported point, **then** status is `unsupported`; a gateway/proxy/malformed 400/404 is `unavailable`; network/timeout/5xx/malformed coverage or alerts gives `unavailable` with null alerts and no all-clear.
- **Given** any location, **when** coverage is decided, **then** it comes from NWS point support rather than country name; alerts exceed 2 MiB fail `unavailable`; forecast-zone-only queries and forecast-code alert derivation are not used.

### R8 · Timestamps, provenance, and correlation are explicit

Forecast and alert results expose unambiguous instants and provenance; all four successful results carry per-call correlation, preserving existing names/timezone.
- **Given** frozen clocks across timezones/DST/midnight/fractional offsets, **when** serialized, **then** instants use RFC 3339 with explicit offset or UTC `Z`, daily date-only values stay local ISO dates, and no constant offset is appended across DST.
- **Given** forecast and alert results, **when** inspected, **then** UTC `retrieved_at`, current model `time`, hourly valid times, alert sent/effective/onset/ends/expires, and `current_age_seconds` have distinct semantics; unknown/future age is null.
- **Given** results and logs, **when** completed, **then** `current_source` is fixed "Open-Meteo model estimate (not a station observation)", `forecast_source` is "Open-Meteo model forecast", alerts expose `provider: NWS` + `coverage` labels, no station/model/generation IDs are invented, no secret/raw upstream body is logged, one per-call `request_id` appears in the result and correlated logs (all four success schemas), while kit error envelopes stay unchanged and omit it.

### R9 · Instructions and docs describe the four-tool safety contract

Model-visible instructions, docs, client/examples, and v0.5.0 release metadata describe the four-tool contract and safety semantics.
- **Given** hourly/daily/alert/geocoding/server instructions, **when** read, **then** hourly/daily/alert/server instructions require `get_weather_alerts` for warnings/safety/briefings making alert claims, explain status semantics, and forbid claiming safety solely from no returned alerts; geocoding instructions document `request_id`; `tests/test_docs.py` asserts this required wording plus stale-pattern checks for the old two-tool catalog/launch paths/version refs.
- **Given** documentation/examples/version metadata, **when** inspected, **then** README, QUICKSTART, config reference, client/docs, examples, compose/Kubernetes versions, `docs/decision-log.md` ADR-0002 departure/interface entry, and version 0.5.0 are updated with no stale patterns.
- **Given** eager/dynamic modes, **when** listing/calling tools, **then** eager exposes exactly four tools, dynamic exposes `search_tools`/`call_tool`/`get_instructions` and discovers/calls all four, and eager remains the default.

### R10 · Offline verification, live record, and delivery are complete

Offline tests cover the contract/failures and a recorded live check plus output-size record exist before delivery.
- **Given** the test suite, **when** it runs, **then** deterministic tests cover R1–R9, malformed 200 JSON/content-type, short/empty hourly time, DST fold/skip exact counts, unit mismatch, nullable values, log redaction including record `extra`, correlation, no-cache call counts, oversized/multi-alert payloads, outbound-guard alert bindings, and alert error codes with no live dependency.
- **Given** the manual check at `docs/demos/2026-12-22-forecast-alerts-units/README.md`, **when** recorded, **then** it states Result, Machine, Versions, Who ran it, Commands, and Observations for all features and uses `json.dumps(structuredContent, separators=(",", ":"), ensure_ascii=False).encode("utf-8")` for v0.4.0 (run from its tag/commit in a temporary worktree or venv) and new hourly `hours=12` using the same location/time/fixture, recording bytes/ratio (budget ≤4×), a representative multi-alert mapped payload, and oversize behavior, with no compact format.
- **Given** delivery, **when** reviews/PR complete, **then** the profile contract implementation review runs, issue-requested extra failure/scope lenses are recorded in `reviews.md` per `docs/reviews/README.md`, fresh reports are saved, and the `github-pr` skill prepares a PR linked `Closes #7` after owner confirmation; merge/tag/publication stay owner-only.

## Decisions

### D1 · Use absolute local-hour boundaries, `forecast_hours`, and malformed-core errors

Request `forecast_hours=hours+1`, `timeformat=unixtime`, and resolved timezone. Compute the boundary as the smallest absolute UTC instant at or after now whose local wall minute/second/microsecond is zero (inject local offset at now, floor local time, add one absolute hour if elapsed); this handles fractional offsets, skipped hours, and repeated folds. Filter epochs from that boundary, serialize with `zoneinfo`, keep exact requested count; daily labels use request-time `utc_offset_seconds`, sunrise/sunset use IANA. Core (`current` object, `hourly.time` numeric list) missing/wrong type -> `internal_error`; shorter value arrays -> null; valid short/empty `hourly.time` -> fewer/zero entries without fabricating. Rejected: `forecast_days=1` slicing, wall-clock boundary add, naive local strings, `zoneinfo` daily labels. Details: notes.md#d1

### D2 · Separate alert provider with explicit status, ordering, bounds, and no cache

Add `WeatherAlertsService` reusing geocoding and an injected UTC clock: verify `/points` with same headers/timeouts, require valid NWS `InvalidPoint` Problem Details for unsupported, call `/alerts/active?point=`, classify failure/malformed/oversized (>2 MiB) as `unavailable` with null alerts; `coverage.supported` true when points verified, false unsupported, null points unverified. Never cache alerts; preserve every alert under cap, map fields once (no raw geometry), source_url/source_id both, sort by severity/urgency ranks then `id` and provider index (missing/null/empty/"unknown"/case variants as Unknown; output originals). Rejected: derived alerts, geocoding-TTL caching, returning empty success (`alerts: []`) for failures/unsupported, truncation. Details: notes.md#d2

### D3 · Validate provider unit metadata and map canonical display units

Use shared unit enum/profiles validating raw provider metadata before mapping canonical display units: metric `°C`, `km/h`, `mm`, `cm`, `m` vs imperial `°F`, `mph`, `in`, `in`, `ft`; provider floats preserved without extra rounding; percentages/directions/UV labels independent. `auto` is explicit: US country_code or normalized legacy country name -> imperial, else metric. Metadata mismatch -> malformed provider (`internal_error`), never relabeled. Legacy cache missing "auto" timezone resolves from provider response (`timezone`) or NWS `/points` `timeZone`; missing/unparseable timezone makes forecast malformed/alert unavailable. Rejected: blind relabeling, host conversion, implicit auto. Details: notes.md#d3

### D4 · Keep existing names and add typed fields additively

Preserve existing JSON names; add typed fields (`requested_hours`, `unit_system`, `request_id` in four success schemas, `weather_code`, `is_day`, current/hourly `uv_index`, provenance fields `current_source`/`forecast_source`, alert/coverage models); nullable `weather`/`weather_code`/direction/`time` and offset timestamps are documented schema changes. `GeocodingResponse` adds only `request_id`; kit error envelopes unchanged and omit it. Alert coverage maps `office`<-`cwa`, `forecast_zone`<-`forecastZone`, `county`<-`county`; alert fields include both `source_url` (`web`) and `source_id` (`@id`/feature id). Rejected: renaming existing fields or raw provider arrays. Details: notes.md#d4

### D5 · Correlate with middleware, sanitize logs, and verify log records

Install per-call UUID middleware via `WeatherMCPServer.create_middleware()`; outer `call_tool` enters scope, inner tool reuses it, direct service calls create fallback; response/log helper reads same ID; remove existing raw upstream-body logging; tests inspect `caplog.records`/extra attributes for sentinel absence and request IDs. Rejected: client-controlled MCP request IDs only, `caplog.text`-only checks. Details: notes.md#d5

### D6 · Map documented Open-Meteo variables and preserve null semantics

Request documented current/hourly/daily variables only, map to shared models (`WindDirection`, measurements), keep `wind_speed`/`weather`; unknown non-null WMO code -> `Unknown (<code>)`, missing code/weather/direction/time -> nulls. Use provider rain/showers/snowfall and hourly snow depth (`m`/`ft`); no precipitation-type inference from total precipitation/temperature. One parameterized provider fetch/validation helper serves hourly and daily for error mapping, decode-outside-network handling, unit metadata, sanitized correlation logs. Rejected: duplicate aliases, raw arrays, temp/precip inference. Details: notes.md#d6

### D7 · Signature bounds/enums, failure taxonomy, and ADR disposition

Use `Annotated` bounds (`hours` 1–48 default 12, `days` 1–16 default 7) and `Literal` units so FastMCP emits `invalid_arguments`; reuse shared `LocationRequest` -> `ToolError("Invalid location")`; decode malformed 200 JSON/content-type outside network exception mapping to `internal_error`; forecast/geocoding provider failures keep fixed `ToolError`/`from None`, malformed forecasts/internal data `internal_error`; alert provider failures/malformed/oversized/coverage failures return typed `unavailable` (only valid NWS invalid-point -> `unsupported`). Record ADR-0002 departure in `docs/decision-log.md`; at close, ADR review decides a superseding ADR for alert availability. Rejected: mixed bounds `ToolError`, raising `ToolError` for alert outages, relabeling malformed 200 as provider `ToolError`. Details: notes.md#d7

### D8 · NWS configuration, headers, release version, and owner-only delivery

`WeatherAPIConfig` adds independently configurable `nws_alerts_url` (`WEATHER_NWS_ALERTS_URL`, default `https://api.weather.gov/alerts/active`), `nws_points_url` (`WEATHER_NWS_POINTS_URL`, default `https://api.weather.gov/points`), and `nws_user_agent` (`WEATHER_NWS_USER_AGENT`, default from package version `mcp-weather/{version} (https://github.com/geosp/mcp-weather)`). Both requests send `User-Agent` + `Accept: application/geo+json`, per-request total/connect 10s/5s, overall 15s deadline, 2 MiB response cap. Bump to 0.5.0, relock, update docs/examples, deliver one PR linked `Closes #7` via `github-pr`; owner merges/tags/publishes. Rejected: country-name checks, forecast-zone-only queries, unversioned delivery. Details: notes.md#d8

## Assumptions

- Nullable `weather`/`weather_code`/direction/current `time` and offset-aware timestamps are documented schema changes; existing field names stay.
- `request_id` is added to all four successful results and correlated logs; kit error envelopes remain unchanged and omit it.
- `LocationData` gains optional validated `country_code`; legacy missing country/timezone "auto" resolves through country-name fallback and provider/NWS timezone metadata; malformed cache fails validation.
- NWS `/points` valid invalid-point Problem Details -> `unsupported`; transport/5xx/other/timeout/malformed/oversized -> `unavailable`; alerts always fresh; `coverage.supported` true/false/null as Terms.
- ADR-0001 remains in force for eager discovery; accepted ADRs are not edited; ADR-0002 departure recorded in decision log and closed at ADR review.
- Live weather/alert presence is not asserted; 2026-12-22 live probes are in notes d1/d2.

## Risks

- DST/fixed-offset boundary drift → absolute-time boundary algorithm, frozen fold/skip/fractional tests, documented daily limitation.
- Alert outage/unknown geography misread as no alerts → separate service, strict status/coverage fixtures, instruction content tests.
- Unit metadata drift/relabeling → validation, canonical mapping, no rounding, metric/imperial/mismatch tests.
- Payload growth → bounded variables, 2 MiB alert cap/oversize→unavailable, multi-alert fixture, hourly ≤4× budget record.
- Correlation/error leakage → UUID only, raw-body removal, `caplog.records`/extra redaction tests.
- Network-reaching/flaky tests → alert modules in outbound guard, provider fakes, no live data.
- Docs/instructions/version drift → doc content/stale/version/lock tests and clean-checkout checks.
- Egress/load issues → rollout documents `api.weather.gov` egress and two uncached requests per alert call.

## Rollout & rollback

No data/cache migration: geocoding entries stay compatible (optional `country_code`); alerts are not cached. Operators must allow outbound HTTPS to `api.weather.gov` (or configured proxies/URLs); each alert call makes two uncached NWS requests (points + active alerts), so egress-restricted deployments get `unavailable` and callers should expect upstream rate-limit/load considerations. All phases go on the issue feature branch and open a PR linked `Closes #7` via `github-pr`; owner merges behind `ci-ok`, tags `v0.5.0`, and lets Docker publish. Rollback reverts the PR merge through a PR behind `ci-ok` and restores deployment refs; no data rollback. Update `AGENTS.md` status on close.

## Open questions

- None

## Impact

- Packages/directories: `mcp_weather/` (config, server, services, `shared/`, `features/{hourly_weather,daily_weather,weather_alerts,geocoding}/`), `tests/`, `tools/`, `docs/plans/`, `docs/demos/`, `docs/reviews/`, `docs/decision-log.md`, `README.md`, `QUICKSTART.md`, `AGENTS.md`, `pyproject.toml`, `uv.lock`, `compose.yaml`, example READMEs.
- Data: geocoding cache adds optional `country_code`; no alert cache or migration.
- Jobs/APIs: four MCP tools; Open-Meteo forecast/geocoding; NWS `/points` and `/alerts/active`; `WEATHER_NWS_*` config; no background jobs.

## Links

- [Issue #7](https://github.com/geosp/mcp-weather/issues/7) — forecast timing, daily forecasts, official alerts, units, timestamps, provenance, and tracing.
- [Open-Meteo forecast docs](https://open-meteo.com/en/docs) — parameters, units, `timeformat`, DST/daily limits.
- [NWS API docs](https://www.weather.gov/documentation/services-web-api) and [geolocation guide](https://www.weather.gov/media/documentation/docs/NWS_Geolocation.pdf) — points/active alerts and point coverage.
- [notes.md](notes.md), [docs/reviews/README.md](../../reviews/README.md), [docs/decision-log.md](../../decision-log.md), [ADR-0001](../../adrs/0001-eager-tool-discovery-default.md), [ADR-0002](../../adrs/0002-typed-tool-outputs-and-structured-errors.md).

## Phases

| Phase | Title | Status | Tasks |
| --- | --- | --- | --- |
| 01 | Shared foundations and rolling hourly forecast | draft | 0/5 |
| 02 | Daily forecasts | draft | 0/4 |
| 03 | Authoritative NWS weather alerts | draft | 0/4 |
| 04 | Docs, release, live verification, and final review | draft | 0/4 |

## Decision log

- 2026-12-22 · Design review rounds 1–2 fixes applied: catalog expansion, status/coverage/ordering/bounds, nullable schema and timestamp changes, log redaction/correlation, instruction content tests, payload caps, validation reuse, and live-record method.
- 2026-12-22 · D7: alert provider failures/malformed/oversized responses return typed `unavailable` with null alerts, deliberately extending ADR-0002; record in `docs/decision-log.md`, and close ADR review decides a superseding ADR for alert availability.
