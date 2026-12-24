---
title: Forecast timing, daily forecasts, alerts, units, and metadata
status: in-progress
created: 2026-12-22
updated: 2026-12-23
risk: rigorous
triggers: [architecture, public-contract]
design_review: { status: passed, rounds: 6, last: 2026-12-23 }
approved: 2026-12-23
adr_review: 2026-12-23
---

# Forecast timing, daily forecasts, alerts, units, and metadata

## Summary

Implement issue #7 as the v0.5.0 contract. Expand the two-tool catalog (`get_hourly_weather`,
`geocode_location`) to four: rolling hourly (default `hours=12`), typed daily (1-16 local days,
default 7 days/metric), and US NWS alerts with explicit `success`/`unavailable`/`unsupported` status,
`coverage.supported` true/false/null, fresh geocoding + up to two uncached NWS requests, a 2 MiB NWS response cap, and no all-clear
on failure. Both forecast tools add metric/imperial/auto units, richer documented Open-Meteo
variables, offset-aware timestamps, and provenance (daily omits `current_source`); all four
successful results and typed alert failure results carry a per-call `request_id` (kit error envelopes omit it). Existing field names remain while new `weather_code`, nullable `weather`/`weather_code`/direction/current `time`, and offset timestamps are documented schema changes. Offline tests stay deterministic and a separate manual live check is recorded; docs/
instructions/config/decision-log/version 0.5.0 update, while the owner keeps merge/tag/publication.
Main risks are DST boundary handling, alert status/ordering, unit drift, payload growth, log
leakage, stale instructions, outbound-guard bypass, and NWS egress/load.

## Why

The v0.4.0 hourly tool requests `forecast_days=1` and slices the first 12 entries, so a morning
request returns mostly elapsed hours from midnight; it also lacks daily forecasts, official alerts,
imperial units, offset-aware instants, provenance, and correlation. A 2026-12-22 evaluation at
09:53 local received only 00:00-11:00 and could not obtain a five-day outlook or the active Flood
Watch from the MCP server. A forecast response without an alert field cannot justify "no alerts".
Verified live provider contracts are in `notes.md`.

## What changes

- Expand catalog from two tools to four: fix rolling hourly selection with bounded `hours` (default
  12)/`units` (default metric), add `get_daily_weather(location, days=7, units="metric")`, and add
  `get_weather_alerts(location)`.
- Use resolved-timezone instants, explicit metric/imperial/auto units with `unit_system`, and
  documented Open-Meteo current/hourly/daily variables with numeric `weather_code`.
- Add offset-aware timestamps, UTC `retrieved_at`, `current_age_seconds`, fixed provenance fields, and per-call `request_id` in all four successful and typed alert results; document nullable-weather/time and timestamp changes.
- Update instructions/docs/config/client/examples, project decision log, version to 0.5.0, offline
  tests, and manual live/output-size record.

### Non-goals

- International alerts, station observations, thunderstorm probability, arbitrary `start_time` or
  historical forecasts, voice formats, or a compact output format.
- Reopening the completed kit upgrade or changing HTTP auth/gateway behavior.
- Alert caching, polling, tags, merges, or publication (owner-owned).

## Terms

- **Horizon**: rolling hourly count (`hours`, default 12, next local boundary onward) or daily count
  (`days`, default 7, starting today's local date).
- **Unit system / profiles**: `UnitChoice = Literal["metric", "imperial", "auto"]`,
  `UnitSystem = Literal["metric", "imperial"]`; profile helpers validate raw provider metadata and
  map canonical display units; returned `unit_system` is effective metric/imperial.
- **Daily record**: one local date with Open-Meteo daily aggregates; today may include earlier hours and daily code is the day's most severe forecast condition.
- **Alert status**: typed `success`, `unavailable`, or `unsupported`; only `success` with a list
  (empty allowed) supports "no active alerts". `/alerts/active` 200 must be a JSON object with a
  `features` list (empty allowed), each feature an object with an object `properties`; any other
  200 body is malformed -> `unavailable` with null alerts (never false empty success).
- **Coverage / coverage object**: NWS point support verified by `GET /points/{latitude},{longitude}`
  (comma-separated, no spaces) for alerts carried by `GET /alerts/active?point=latitude,longitude`.
  `coverage` is always present with `provider: "NWS"`, `scope: "US National Weather Service active
  alerts by point (county and forecast zones); not exhaustive of all official products"`, and
  `supported: bool | null` (true when `/points` verified support even if alerts later fail; false
  only valid `InvalidPoint` Problem Details; null when `/points` could not be verified).
  `WeatherAlertsResponse` also has top-level `provider: "NWS"` and `timezone: str | None` resolved in
  order: valid `/points` `properties.timeZone`, valid location IANA timezone, else null; never blocks
  `unsupported`.
- **NWS / Problem Details / InvalidPoint / WMO code**: NWS is `api.weather.gov`; Problem Details is
  its RFC 7807-style JSON error body; `InvalidPoint` acceptance requires HTTP 400/404,
  `Content-Type: application/problem+json` (media type parsed ignoring parameters such as charset), and JSON object `type` exactly
  `"https://api.weather.gov/problems/InvalidPoint"` with `status` matching the HTTP status; all
  other 400/404/JSON bodies are `unavailable`. WMO code is Open-Meteo's numeric code mapped to
  labels. NWS source keys include `cwa` (office), `forecastZone`, `county`, `areaDesc`,
  `instruction`, `senderName`, `web`, and `@id`.
- **Provenance**: fixed top-level strings `current_source` = `"Open-Meteo model estimate (not a station observation)"` (forecast/hourly only), `forecast_source` = `"Open-Meteo model forecast"` (daily omits `current_source`), alert top-level `provider: "NWS"` + `coverage` labels; no station/model-run/observation IDs are invented.
- **Correlation ID**: opaque per-call ID in all four successful structured results and all typed
  alert results (`success`/`unavailable`/`unsupported`) plus correlated logs emitted inside
  tool/service scope; kit error envelopes/logs stay unchanged and omit it.
- **Eager/dynamic discovery**: kit modes; eager lists all four tools directly (default per
  ADR-0001); dynamic exposes `search_tools`/`call_tool`/`get_instructions` and dispatches all four.
- **Error taxonomy / `LocationRequest` / `ToolError`**: kit codes `invalid_arguments`, `tool_error`,
  `internal_error`; `ToolError` without cause maps to `tool_error`, unexpected errors to
  `internal_error`; `LocationRequest` is the shared Pydantic validation base in
  `mcp_weather/shared/models.py`; malformed 200 JSON/decoded body maps to `internal_error` (forecast/geocoding) or typed alert unavailability, while network/timeout/body-read `ClientError` remain provider failures.
- **`LocationInfo` / `LocationData` / geocoding cache**: `LocationData` holds resolved location,
  country, optional `country_code` (uppercase ISO alpha-2 or None), coordinates, timezone; `LocationInfo` in
  `mcp_weather/shared/models.py` validates complete records before memory/Redis reads/writes and
  accepts valid IANA timezone names or `"auto"` (invalid IANA values are normalized to `"auto"`). Legacy entries may lack `country_code`/timezone. `WindDirection` has
  `degrees: float | None` and `cardinal: str | None`. `WeatherAPIConfig` is the existing Pydantic
  settings class in `mcp_weather/config.py`. `is_day` is `bool | None` from provider 0/1 (null when
  absent).
- **Middleware / outbound guard / `caplog`**: FastMCP middleware returned by
  `WeatherMCPServer.create_middleware()` wraps tool calls; `tests/conftest.py` autouse guard patches
  every module binding `ClientSession` (including `mcp_weather.weather_alerts_service` and
  `mcp_weather.features.weather_alerts.tool`; unpatched imports are caught by
  `tests/test_outbound_guard.py`); `caplog` is pytest's logging fixture and tests inspect
  `LogRecord` text and extra attributes.
- **Review profile/lenses**: `docs/reviews/README.md` `small` profile runs the contract lens for
  implementation review; issue-requested failure/scope lenses are recorded as owner request in
  `reviews.md`, and freshly saved reports are required before done.
- **ADR-0002 / ADR review**: ADR-0002 requires provider failures to raise fixed safe `ToolError` and
  malformed payloads to map to `internal_error`; alert availability deliberately departs; accepted
  ADRs are never edited, and plan close records whether new ADRs supersede them.
- **`mcp-service-kit` / `ci-ok`**: base server/CLI/config, output-schema validation, and
  error-envelope kit; `ci-ok` is the repository's aggregate CI check.
- **`notes.md` / `service_description`**: `notes.md` is the plan folder's evidence/mechanics input; `WeatherMCPServer.service_description` is the dynamic-mode bootstrap description updated with server instructions.
- **`WEATHER_NWS_*` deployment config**: `WEATHER_NWS_ALERTS_URL`, `WEATHER_NWS_POINTS_URL`, `WEATHER_NWS_USER_AGENT` are documented in config reference and deployment examples/manifests.

## Requirements

### R1 · Rolling hourly forecast returns upcoming local instants

`get_hourly_weather` returns the next requested local hours (default `hours=12`) in the resolved
location's timezone, never historical periods; `requested_hours` is the requested integer count
(list length may be lower); malformed core fails, shorter value arrays yield nulls, and valid
short/empty time lists return fewer/zero entries without fabricating.
- **Given** frozen local 10:30 and `hours=12`, **when** hourly epochs include 10:00, **then** the response contains 11:00-22:00 with no elapsed periods.
- **Given** frozen local time exactly 10:00 or 23:30, **when** `hours=12` is requested, **then** the horizon starts at 10:00 or crosses the next local date at 23:30 with offsets.
- **Given** fractional-offset, spring-forward skipped, or fall-back repeated local hours, **when** serialized, **then** the boundary is computed in absolute UTC with IANA conversion, provider epochs at/after it are ordered with correct IANA offsets, and nothing is fabricated or duplicated; if fixed-offset provider epochs do not align with a fractional-offset DST boundary, the first returned epoch may be just after the boundary and the limitation is documented.
- **Given** `hours` omitted or 1-48, **when** called, **then** it defaults to 12 or accepts valid bounds; invalid types/ranges/`units` are rejected as `invalid_arguments`.
- **Given** shorter value arrays, malformed core, or valid short/empty `hourly.time`, **when** parsed, **then** missing value indexes yield null; non-object top-level response, non-object `current`/`hourly`, or missing/non-list/wrong-type `hourly.time` fails `internal_error`; valid short/empty hourly time returns fewer/zero future entries; the old `{}` empty-forecast test now expects malformed-provider failure.

### R2 · Units are explicit, validated, and exposed

Both forecast tools accept `units` in `metric`, `imperial`, or `auto`, default to metric, report
effective `unit_system`, and keep provider numeric precision.
- **Given** no `units`, **when** hourly or daily is called, **then** metric is used.
- **Given** explicit units or `auto`, **when** called, **then** temperatures use `°C`/`°F`, wind/gusts `km/h`/`mph`, precipitation/rain/showers `mm`/`in`, snowfall `cm`/`in`, snow depth `m`/`ft`, while humidity/probability/cloud `%`, wind direction `°`, and UV index labels stay independent; raw provider metadata (`°C`/`°F`, `km/h`/`mp/h`, `mm`/`inch`, `cm`/`inch`, `m`/`ft`) is validated, and provider floats are not rounded.
- **Given** `auto` and a US location, **when** called, **then** imperial is used; non-US/unknown country uses metric; legacy country-name US fallback uses imperial; location alone never selects units without `auto`.
- **Given** invalid enum, metadata mismatch, or null measurements, **when** called, **then** invalid enums are rejected, mismatch fails as malformed provider data (`internal_error`) without relabeling, and nulls stay null with expected units.

### R3 · Daily forecasts are typed, chronological, and bounded

`get_daily_weather(location, days=7, units="metric")` returns one chronological provider-intended local date record per day; `date` is the provider's calendar label derived with request-time `utc_offset_seconds` (not re-derived via `zoneinfo`) despite DST-window limits, while sunrise/sunset are IANA-converted instants.
- **Given** `days` 1-16 (default 7), **when** data is available, **then** records include local `date`, weather code/label, min/max temperature and feels-like, max precipitation probability, precipitation total, max wind/gusts, dominant wind direction, sunrise/sunset, and max UV index in requested units.
- **Given** invalid horizons/enums or missing daily values, **when** called/serialized, **then** bad inputs are rejected safely and missing measurements stay null (never zero/clear skies).
- **Given** shorter value arrays, malformed daily core (`daily` missing/non-object or `daily.time` missing/non-list/wrong-type epochs), or valid short `daily.time`, **when** parsed, **then** shorter arrays yield nulls, malformed core fails `internal_error`, valid short time returns fewer records without fabricating, and provider fixed-offset daily window/DST label limitation is documented/tested with a frozen DST fixture.

### R4 · Current/hourly records expose documented weather variables

Current and hourly records include documented Open-Meteo variables while preserving existing field
names; nullable `weather`/`weather_code`/direction and missing `current.time` replace old defaults.
- **Given** documented provider variables, **when** mapped, **then** records include `weather_code`, `feels_like`, `humidity`, wind direction (degrees/cardinal), gusts, cloud cover, UV index (current and hourly), rain/showers/snowfall, hourly snow depth, and `is_day` when provided.
- **Given** missing values or unknown WMO codes, **when** serialized, **then** measurements stay null, missing `weather_code`/`weather` are null, unknown non-null code keeps numeric `weather_code` with `Unknown (<code>)`, missing direction is null (never `N`), and missing current time yields null `time`/`current_age_seconds` (wrong-type time malformed).
- **Given** precipitation fields, **when** presented, **then** provider rain/showers/snowfall and snow depth stay distinct from liquid-equivalent precipitation; no rain/snow/ice is inferred from total precipitation/temperature.

### R5 · Alert results expose verified availability status

`get_weather_alerts(location)` validates location and geocodes first (existing structured
`tool_error` before any NWS call), then returns typed status/coverage results with `request_id` in
every typed response.
- **Given** `/points` verifies support and `/alerts/active` returns alerts/empty list, **when** called, **then** `status` is `success`, `alerts` is a list, `coverage.supported` is true, and `timezone` is resolved or null.
- **Given** `/points` verifies support then `/alerts/active` times out, errors, is malformed, or is oversized, **when** called, **then** `status` is `unavailable`, `alerts` is null, and `coverage.supported` remains true.
- **Given** `/points` times out/errors/is malformed/is oversized or returns other 400/404, **when** called, **then** `status` is `unavailable`, `alerts` is null, and `coverage.supported` is null.
- **Given** valid NWS `InvalidPoint` Problem Details 400/404, **when** classified, **then** `status` is `unsupported`, `alerts` is null, `coverage.supported` is false, and response `timezone` may be null.
- **Given** invalid location or geocoding failure, **when** called, **then** existing error behavior remains before NWS calls; alerts use fresh geocoding bypassing the geocoding cache (no cache read/write) and call NWS fresh, so repeated calls leave cache unchanged.
- **Given** forecast responses, **when** inspected, **then** they contain no alert claim or derived official alert, and instructions forbid using them to justify "no alerts".

### R6 · Alert records preserve authority and deterministic ordering

Active alerts preserve official fields/wording, unknown classifications, and future-onset watches.
- **Given** polygon/non-polygon alerts, **when** mapped, **then** `id`, event, severity, urgency, certainty, headline, description, `instruction`, `area_desc`, `status`, `message_type`, sent/effective/onset/ends/expires, `sender_name`, `source_url` (`web`), and `source_id` (`@id` else feature id) are preserved without truncation; both URLs/IDs stay when present.
- **Given** future-onset watch with `expires` distinct from `ends`, **when** returned, **then** it is retained and both remain distinct; no end time is invented.
- **Given** unknown/missing classifications, **when** sorted, **then** output preserves originals and sort key is `(sev_key, urg_key, id_casefold, provider_index)`: `sev_key` = `(0,"")` Extreme, `(1,"")` Severe, `(2,"")` Moderate, `(3,"")` Minor, `(4,"")` for missing/null/empty/`"unknown"` casefold, otherwise `(5, casefold)`; `urg_key` = `(0,"")` Immediate, `(1,"")` Expected, `(2,"")` Future, `(3,"")` Past, `(4,"")` missing/null/empty/`"unknown"`, otherwise `(5, casefold)`; known values match case-insensitively; `id` is required (`properties.id` else `feature.id`, both missing -> malformed `unavailable`) and `provider_index` breaks ties.
- **Given** upstream alert response over 2 MiB, **when** received, **then** result is `unavailable` with null alerts; otherwise every provider alert is retained without truncation.

### R7 · NWS alerts use documented coverage, headers, failure semantics, and bounds

The alert provider verifies NWS point coverage and calls both NWS endpoints with documented
headers, strict bounds, and classification rules.
- **Given** alert lookup, **when** requests are sent, **then** both `/points/{latitude},{longitude}` and `/alerts/active?point=latitude,longitude` use the same `User-Agent` (`WEATHER_NWS_USER_AGENT`), `Accept: application/geo+json`, per-request total/connect timeouts 10s/5s, one overall 15s deadline, and a 2 MiB response cap.
- **Given** `/points` returns 400/404, **when** body is valid `InvalidPoint` Problem Details per Terms, **then** status is `unsupported`; gateway/proxy/malformed 400/404, network/timeout/5xx/malformed coverage/alerts, or oversized bodies are `unavailable` with null alerts and no all-clear.
- **Given** `/points` returns 200, **when** body is a JSON Feature with an object `properties`, **then** coverage is supported (optional `cwa`/`forecastZone`/`county` strings and valid `timeZone` populate metadata, missing/invalid optional fields do not invalidate support); non-object/missing `properties`/non-JSON is `unavailable`; coverage comes from NWS point support rather than country name; no forecast-zone-only queries or forecast-code alert derivation.

### R8 · Timestamps, provenance, and logging/correlation are explicit

Forecast and alert results expose unambiguous instants and provenance; all four successful results
expose per-call correlation without leaking secrets/raw upstream bodies.
- **Given** frozen clocks across timezones/DST/midnight/fractional offsets, **when** serialized, **then** instants use RFC 3339 with explicit offset or UTC `Z`, date-only daily values stay local ISO dates, and no constant offset is appended across DST.
- **Given** forecast/alert results, **when** inspected, **then** `retrieved_at` (UTC), `current_conditions.time`, hourly valid times, alert sent/effective/onset/ends/expires have distinct semantics; `current_age_seconds` is `None` when current time is missing/unparseable/future, otherwise `int((retrieved_at - current_time).total_seconds())` (nonnegative floor), and wrong-type time is malformed.
- **Given** provenance fields, **when** inspected, **then** `current_source = "Open-Meteo model estimate (not a station observation)"`, `forecast_source = "Open-Meteo model forecast"` (daily has no `current_source`), alerts expose top-level `provider: "NWS"`, `coverage.provider: "NWS"`, fixed `scope`, and no station/model/generation IDs are invented.
- **Given** logging/correlation, **when** a call completes, **then** all four successful results and typed alert results (`success`/`unavailable`/`unsupported`) carry one per-call `request_id`; correlated logs inside tool/service middleware scope carry it while kit error envelopes/logs remain unchanged and omit it; logs never contain raw upstream bodies, secret content, or unfiltered exception text (only fixed safe messages/exception class); tests inspect `caplog.records`/extra values, two calls differ, and dynamic inner logs reuse outer ID.

### R9 · Instructions, docs, release, and verification cover the contract

Model-visible instructions, docs, project decision log, client/examples, and v0.5.0 metadata
describe the four-tool contract and safety semantics.
- **Given** hourly/daily/alert/server instructions and `service_description`, **when** read, **then** hourly/daily/alert/server items require `get_weather_alerts` for warnings/safety/briefings, explain status semantics, ignore no-all-clear from forecasts, and geocoding instructions document `request_id`; `tests/test_docs.py` asserts this wording and stale patterns (old two-tool catalog/launch paths/version refs/module READMEs/compose).
- **Given** docs/examples/version metadata, **when** inspected, **then** README/QUICKSTART/config reference/client docs/examples/compose/Kubernetes refs are updated, `docs/decision-log.md` records the ADR-0002 departure/qualification as a new row qualifying the earlier row, and version metadata is 0.5.0 with no stale patterns.
- **Given** eager/dynamic modes, **when** listing/calling tools, **then** eager exposes exactly `geocode_location`, `get_hourly_weather`, `get_daily_weather`, `get_weather_alerts`; dynamic exposes `search_tools`/`call_tool`/`get_instructions` and discovers/calls all four; eager remains default.

### R10 · Offline verification, manual live check, output-size record, and delivery

Deterministic tests stay offline; a separate manual live check and reproducible fixture-backed
output-size record document runtime behavior.
- **Given** test suite, **when** run, **then** deterministic tests cover R1-R9, malformed 200 JSON/body-read errors for forecast/geocoding, short/empty hourly/daily time, US DST fold/skip exact counts and fractional-offset timezone conversion, unit mismatch, nullable values, `current_age_seconds` formula, log redaction including record `extra` and sentinel exceptions, correlation, no-cache call count, oversized/multi-alert payloads, outbound-guard alert bindings, dynamic `get_instructions`, and alert error codes with no live dependency.
- **Given** manual check at `docs/demos/2026-12-22-forecast-alerts-units/README.md`, **when** recorded, **then** it states Result, Machine, Versions, Who ran it, Commands, and Observations for rolling hourly/daily, units/auto, variables, timezone/offset/provenance/request ID, and records the observed status (`success` incl. empty, `unsupported`, or `unavailable`) for each attempted NWS lookup; live provider data is never deterministic test input.
- **Given** output-size measurement, **when** recorded, **then** v0.4.0 (tag `v0.4.0` in a temporary worktree/venv) and the new version call one frozen local fixture server serving both Open-Meteo forecast and `/v1/search` geocoding responses from one dataset transformed by request parameters (`forecast_days` old ISO vs `forecast_hours`/`timeformat=unixtime` new), with new service clock pinned to fixture timestamp, commands recorded, and assertion both return 12 hourly entries; serialized `structuredContent` uses `json.dumps(..., separators=(",", ":"), ensure_ascii=False).encode("utf-8")` for hourly `hours=12` (acceptance: bytes <=4x v0.4.0; >4x fails review unless owner-approved trimming/justification recorded) plus fixture-backed mapped multi-alert payload and oversize behavior, no compact format.
- **Given** delivery, **when** reviews/PR complete, **then** profile contract review runs, issue-requested failure/scope lenses are recorded in `reviews.md` per `docs/reviews/README.md`, fresh reports are saved, and `github-pr` prepares a PR linked `Closes #7`; merge/tag/publication stay owner-only.

## Decisions

### D1 · Use corrected absolute local-hour boundaries and malformed-core errors

Request `forecast_hours=hours+2` (bounded buffer for filtering; ≤50), `timeformat=unixtime`, and `timezone=<location IANA>` or `auto` when legacy cache timezone is `"auto"`; validate Open-Meteo response IANA timezone after response. Boundary: `local = now_utc.astimezone(tz)`; `offset = local.utcoffset()`; `floor_local = floor((now_utc.timestamp() + offset.total_seconds()) / 3600) * 3600`; `candidate = datetime.fromtimestamp(floor_local - offset.total_seconds(), UTC)`; if `candidate < now_utc`, add 3600s; then advance minute-by-minute while `candidate.astimezone(tz)` has nonzero minute/second/microsecond. Filter epochs `>= candidate`, take first `hours` provider epochs, serialize with `zoneinfo`; no fabricated local-hour timestamp when fixed-offset provider epochs do not align (document limitation). Whole-hour DST spring/fall exact boundary/count tested; fractional-offset timezone normal conversion tested; no exotic fractional-DST exact-hour promise. Core: object response, object `current`, object `hourly` with numeric `time` list; missing/wrong type -> `internal_error`; shorter value arrays -> null; valid short/empty `hourly.time` -> fewer/zero entries. Daily core (`daily` object, `daily.time` numeric list) same split. Daily `date` uses provider request-time `utc_offset_seconds` (provider-intended label, not `zoneinfo` re-derivation); sunrise/sunset use IANA; DST daily-window limitation documented/tested. Rejected: `forecast_days=1` slicing, wall-clock boundary add, naive local strings, `zoneinfo` daily labels. Details: notes.md#d1

### D2 · Separate alert provider with explicit status, ordering, bounds, and no cache

Add `WeatherAlertsService` in `mcp_weather/weather_alerts_service.py` reusing geocoding with cache bypass (no geocoding cache read/write) and injected UTC clock. Validate location/geocode first (failures keep existing `ToolError` before NWS calls); then enforce both endpoints' shared headers (`User-Agent` from `WEATHER_NWS_USER_AGENT`, `Accept: application/geo+json`), per-request total/connect timeouts 10s/5s, one overall 15s deadline, and 2 MiB response cap. Valid `/points` 400/404 requires Problem Details per Terms (`application/problem+json` media type, parameters ignored, exact `type`, matching `status`) -> `unsupported` with coverage `provider: "NWS"`, fixed `scope`, `supported: false`, alerts null, timezone nullable. `/points` 200 must be a JSON Feature with an object `properties` (optional `cwa`/`forecastZone`/`county`/`timeZone`; missing/invalid optional fields do not invalidate support), else malformed coverage -> `unavailable`, supported null. Other `/points` 400/404/gateway/malformed/transport/timeout/5xx/oversized -> `unavailable`, supported null. Supported points + `/alerts/active` 200 valid FeatureCollection (JSON object with `features` list, each feature object with object `properties`; empty list allowed) -> `success`, list, supported true; supported points + `/alerts/active` failure/malformed/missing-or-non-list `features`/oversized (>2 MiB via bounded stream read)/non-object feature/properties -> `unavailable`, null, supported true. Never cache alerts; enforce the 2 MiB cap while streaming/bounded-reading response bytes (never unbounded buffer), fail oversize `unavailable`; preserve every alert under cap; map fields once (no raw geometry), keep both `source_url`/`source_id`, `id` precedence per R6, sort by `(sev_key, urg_key, id_casefold, provider_index)` per R6; preserve originals/future onsets. All typed alert responses (`success`/`unavailable`/`unsupported`) carry `request_id`; kit error envelopes unchanged/omit it. Rejected: derived alerts, geocoding-TTL caching, empty success (`alerts: []`) for failures/unsupported, truncation, country/name coverage checks. Details: notes.md#d2

### D3 · Validate provider unit metadata, timezone cache, and display units

`UnitChoice`/`UnitSystem` profiles validate raw provider metadata (`°C`/`°F`, `km/h`/`mp/h`, `mm`/`inch`, `cm`/`inch`, `m`/`ft`) before mapping canonical display units (`°C`/`°F`, `km/h`/`mph`, `mm`/`in`, `cm`/`in`, `m`/`ft`); provider floats are preserved without extra rounding; humidity/probability/cloud `%`, wind direction `°`, and UV index labels stay independent. `auto` is explicit: US `country_code == "US"` or normalized legacy country name (`United States`, `United States of America`, `USA`) -> imperial, else metric. `LocationInfo` validates cached timezone as a valid IANA name or `"auto"`; invalid IANA strings are normalized to `"auto"`. Forecast/daily send `timezone=auto` when legacy auto and validate response timezone before boundary/serialization; metadata/timezone response errors -> `internal_error` (never relabel). Alerts timezone precedence per Terms. Rejected: blind relabeling, host conversion, implicit auto. Details: notes.md#d3

### D4 · Keep existing names and publish one authoritative additive schema inventory

Preserve existing JSON names. Authoritative inventory (also notes.md#d4): `WeatherResponse` keeps `location`, `country`, `coordinates`, `timezone`, `current_conditions`, `hourly_forecast`, `data_source`; adds `unit_system`, `requested_hours: int` (requested count; list length may be lower), `retrieved_at` UTC, `current_age_seconds: int | None`, `current_source`, `forecast_source`, `request_id`. `CurrentConditions` keeps `temperature`, `feels_like`, `humidity`, `precipitation`, `wind` (`WindData` with optional `gust_speed`), `weather`, `time`; adds `weather_code: int | None`, `is_day: bool | None`, `cloud_cover`, `uv_index`, `rain`, `showers`, `snowfall`; `weather`/`time` nullable. `HourlyForecast` keeps `time`, `temperature`, `precipitation_probability`, `precipitation`, `weather`, `wind_speed`; adds `weather_code`, `feels_like`, `humidity`, `wind_gusts`, `wind_direction` (`WindDirection(degrees, cardinal)`), `cloud_cover`, `uv_index`, `rain`, `showers`, `snowfall`, `snow_depth`, `is_day`; `weather` nullable. `DailyWeatherResponse` keeps `location`, `country`, `coordinates`, `timezone`, `data_source`; adds `requested_days`, `unit_system`, `retrieved_at`, `forecast_source`, `request_id`, `daily_forecast`: list of `DailyForecast(date, weather, weather_code, temperature_max, temperature_min, feels_like_max, feels_like_min, precipitation_probability_max, precipitation_total, wind_speed_max, wind_gusts_max, wind_direction, sunrise, sunset, uv_index_max)`. `WeatherAlertsResponse` keeps `location`, `country`, `coordinates`; adds `timezone: str | None`, `provider: "NWS"`, `coverage` (`provider`, `scope`, `supported: bool | None`, optional `office`/`forecast_zone`/`county`), `retrieved_at`, `status`, `alerts: list[WeatherAlert] | None`, `request_id`; `WeatherAlert` maps NWS keys per R6 preserving nulls/strings. `GeocodingResponse` adds only `request_id`. New hourly request model is `HourlyWeatherRequest(LocationRequest)` with `hours: int = 12` (1-48) and `units: UnitChoice = "metric"`; legacy `ForecastRequest` remains unchanged/deprecated (1-7), and `DailyWeatherRequest` owns 1-16. Rejected: renaming fields or returning raw arrays. Details: notes.md#d4

### D5 · Correlate with middleware, sanitize logs, and verify log records

Install per-call UUID middleware via `WeatherMCPServer.create_middleware()`; outer proxy/call_tool enters scope, inner tool reuses ID, direct service calls create fallback; response/log helpers read same ID. Update existing hourly/geocoding tool-handler logs and forecast/geocoding/alert provider logs to correlated helpers; remove raw upstream-body logging and avoid `{e}` interpolation (log fixed safe message and exception class only). Tests inspect `caplog.records` and all extra record attributes for raw-body/secret/exception-message sentinel absence and returned IDs; two calls differ; dynamic inner logs reuse outer ID. Correlated logs are those emitted inside our middleware/service scope; kit's outer normalized error envelope/log remains unchanged and omits ID. Rejected: client-controlled MCP IDs only, `caplog.text`-only checks, raw exception text. Details: notes.md#d5

### D6 · Map documented Open-Meteo variables and preserve null semantics

Request documented current/hourly/daily variables only, map to shared models (`WindDirection` fields `degrees`/`cardinal`, measurements), keep `wind_speed`/`weather`; missing `weather_code`/`weather`/direction -> null; unknown non-null WMO code -> numeric code + `Unknown (<code>)`; `is_day` bool or null; current request omits `snow_depth` (hourly only). One parameterized `_fetch_weather` helper in `mcp_weather/weather_service.py` serves hourly and daily for error mapping, bounded body read inside network error mapping and JSON decode outside it (decode errors -> `internal_error`; network/timeout/body-read `ClientError` keep provider failure), unit metadata (`%`/`°`/UV when present), sanitized correlation logs; apply same decode fix in `mcp_weather/geocoding_service.py`. Use provider rain/showers/snowfall and hourly snow depth (`m`/`ft`); no precipitation-type inference from total precipitation/temperature. Rejected: duplicate aliases, raw arrays, temperature/precip inference. Details: notes.md#d6

### D7 · Signature bounds/enums, precedence, failure taxonomy, and ADR disposition

Use `Annotated` bounds (`hours` 1-48 default 12, `days` 1-16 default 7) and `Literal` units so FastMCP emits `invalid_arguments`; request models inherit shared `LocationRequest` and emit `ToolError("Invalid location")` before provider calls. Forecast/geocoding provider failures keep fixed `ToolError`/`from None`; malformed 200 JSON decode errors and malformed internal core data map to `internal_error`; network/timeout/body-read `ClientError` keep provider failure mapping; alert validation/geocoding failures keep `tool_error`; only valid `InvalidPoint` Problem Details per Terms -> `unsupported`; alert provider timeout/HTTP/network/malformed/oversized/coverage failure -> typed `unavailable` with null alerts and `request_id` (all typed alert results). Record ADR-0002 departure/qualification in `docs/decision-log.md` during phase 3 implementation (new row superseding/qualifying both earlier provider rows); at close, ADR review decides a superseding ADR for alert availability while ADR-0002 remains for other providers. Rejected: relabeling malformed 200 as provider `ToolError`, raising `ToolError` for alert provider outages. Details: notes.md#d7

### D8 · NWS configuration, timing, version, and owner-only delivery

`WeatherAPIConfig` (existing Pydantic settings class in `mcp_weather/config.py`) adds independent `nws_alerts_url` (`WEATHER_NWS_ALERTS_URL`, default `https://api.weather.gov/alerts/active`), `nws_points_url` (`WEATHER_NWS_POINTS_URL`, default `https://api.weather.gov/points`), and `nws_user_agent` (`WEATHER_NWS_USER_AGENT`), default derived via existing `importlib.metadata.version`/`PackageNotFoundError` fallback pattern as `mcp-weather/{version} (https://github.com/geosp/mcp-weather)`. Both endpoints send `User-Agent`/`Accept: application/geo+json`, per-request total/connect 10s/5s, one overall 15s deadline, 2 MiB cap; up to three uncached upstream requests per alert call (one fresh geocoding + up to two NWS; zero NWS on validation/geocoding failure, one NWS on `/points` failure/invalid-point). Bump to 0.5.0, relock with `uvx --from uv==0.13.5 uv lock` (add to root `AGENTS.md` checks if missing), update docs/examples/egress/load notes, and deliver one PR via `github-pr` linked `Closes #7`; owner merges and tags/publishes. Rejected: country-name checks, forecast-zone-only queries, unversioned delivery. Details: notes.md#d8

## Assumptions

- Additive fields, nullable `weather`/`weather_code`/direction/current `time`/alert `timezone`, and offset timestamps are documented schema changes; existing field names stay.
- `request_id` is present in all four successful results and all typed alert results (`success`/`unavailable`/`unsupported`); correlated logs inside tool/service middleware scope carry it; kit error envelopes/logs arbitrary text stay unchanged/omit it.
- `LocationData` gains optional `country_code` normalized to uppercase ISO 3166-1 alpha-2 (trimmed) or `None` when absent/invalid (lowercase accepted/normalized; tests cover lowercase/invalid); legacy missing country/timezone "auto" resolves via country-name/metric fallback and provider timezone; invalid IANA cached timezone is normalized to "auto"; malformed records fail validation.
- NWS `/points` valid `InvalidPoint` Problem Details per Terms -> `unsupported`; transport/5xx/timeout/malformed/oversized/other HTTP 400/404 -> `unavailable`; alerts always fresh; `coverage.supported` true/false/null as Terms; alert `timezone` nullable.
- ADR-0001 remains in force for eager discovery (catalog now four); accepted ADRs are not edited; alert availability departure recorded in decision log and closed at ADR review.
- Live weather/alert presence is not asserted; live probes in notes d1/d2 are pre-plan evidence, distinct from the manual demo record.

## Risks

- DST/fixed-offset boundary drift -> corrected Boundary algorithm with fractional-DST tests.
- Alert outage/unknown geography misread as no alert -> separate service, strict Problem Details/status/coverage fixtures, instruction content tests.
- Unit metadata drift/relabeling -> validation, canonical mapping, no rounding, metric/imperial/mismatch tests.
- Payload growth/context limits -> bounded variables, 2 MiB provider cap/oversize->unavailable, multi-alert fixture, reproducible ≤4x hourly comparison.
- Correlation/error leakage -> UUID only, raw-body/log-exception production removal, caplog record/extra tests.
- Network-reaching tests -> autouse outbound guard includes new modules, provider fakes, fixture-backed comparisons.
- Docs/instructions/version drift -> content/stale/version/lock tests and per-phase clean-checkout checks.
- Egress/load issues -> rollout/docs document NWS egress and up to three uncached upstream requests per alert call (one fresh geocoding + up to two NWS).

## Rollout & rollback

No data/cache migration: geocoding entries stay compatible; alerts are not cached. Operators must allow outbound HTTPS to `api.weather.gov` (or configured URL/proxy); each alert call makes up to three uncached upstream requests (one fresh geocoding + up to two NWS; zero NWS on validation/geocoding failure, one NWS on `/points` failure/invalid-point), so egress-restricted deployments yield `unavailable` and callers should expect upstream rate-limit/load. Run AGENTS checks from clean checkout before each phase's first implementation review. All phases go on the issue branch and open a PR linked `Closes #7` via `github-pr`; owner merges after `ci-ok` (required check), tags `v0.5.0`, and lets Docker publish. Rollback reverts the PR merge through a PR behind `ci-ok` and restores deployment refs; no data rollback. Update `AGENTS.md` status on close.

## Open questions

- None.

## Impact

- Packages/dirs: `mcp_weather/` (config, server, services, `shared/`, `features/{hourly_weather,daily_weather,weather_alerts,geocoding}/`), `tests/`, `tools/`, `docs/plans/`, `docs/demos/`, `docs/reviews/`, `docs/decision-log.md`, `README.md`, `QUICKSTART.md`, `AGENTS.md`, `pyproject.toml`, `uv.lock`, `compose.yaml`, example READMEs.
- Data: geocoding cache adds optional `country_code`; no migration; no alert cache.
- Jobs/APIs: four MCP tools (`geocode_location`, `get_hourly_weather`, `get_daily_weather`, `get_weather_alerts`); Open-Meteo forecast/geocoding; NWS `/points` + `/alerts/active`; `WEATHER_*` config keys; no background jobs.

## Links

- [Issue #7](https://github.com/geosp/mcp-weather/issues/7)
- [Open-Meteo forecast docs](https://open-meteo.com/en/docs)
- [NWS API docs](https://www.weather.gov/documentation/services-web-api)
- [Geolocation guide](https://www.weather.gov/media/documentation/docs/NWS_Geolocation.pdf)
- [notes.md](notes.md) · [docs/reviews/README.md](../../reviews/README.md) · [docs/decision-log.md](../../decision-log.md) · [ADR-0001](../../adrs/0001-eager-tool-discovery-default.md) · [ADR-0002](../../adrs/0002-typed-tool-outputs-and-structured-errors.md)

## Phases

| Phase | Title | Status | Tasks |
| --- | --- | --- | --- |
| 01 | Shared foundations and rolling hourly forecast | done | 5/5 |
| 02 | Daily forecasts | done | 4/4 |
| 03 | Authoritative NWS weather alerts | done | 4/4 |
| 04 | Docs, release, live verification, and final review | impl-reviewed | 4/4 |

## Decision log

- 2026-12-23 · Close-time ADR review: ADR-0002 remains accepted for forecast/geocoding error handling; NWS alert typed `unavailable`/`unsupported` results are the narrow recorded departure qualified in `docs/decision-log.md`, and no superseding ADR is opened.
- 2026-12-23 · Design review round 6 fixes applied: clear D2 status grammar, hours+2/boundary task consistency, FeatureCollection/200 shape validation, bounded-read/JSON-decode network taxonomy, 2 MiB streaming cap, three-upstream request accounting, country_code normalization, phase 1 tzdata check, and two earlier decision-log rows; no additional rounds per owner direction to avoid impractical edge-case obsession.
- 2026-12-23 · Design review round 5 fixes applied: restored Provenance term, provider-intended daily date contract, authoritative schema inventory/new HourlyWeatherRequest, invalid IANA normalization, alert fresh geocoding cache bypass, hours+2 buffer with realistic DST limitation, fixture geocoding, fixed internal links, and practical minor cleanups; plan remains `changes-requested` pending round 6.

- 2026-12-22 · D7: alert provider failures/malformed/oversized responses return typed `unavailable` with null alerts, deliberately extending ADR-0002; record in `docs/decision-log.md` during phase 3, qualify both earlier provider rows, and decide superseding ADR at close.
