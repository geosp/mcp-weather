---
title: Forecast timing, daily forecasts, alerts, units, and metadata
status: draft
created: 2026-12-22
updated: 2026-12-22
risk: rigorous
triggers: [architecture, public-contract]
design_review: { status: changes-requested, rounds: 4, last: 2026-12-22 }
approved: null
adr_review: null
---

# Forecast timing, daily forecasts, alerts, units, and metadata

## Summary

Implement issue #7 as the v0.5.0 contract. Expand the current two-tool catalog
(`get_hourly_weather`, `geocode_location`) to four: rolling `get_hourly_weather` (default
`hours=12`), typed `get_daily_weather` (1–16 local days, default metric units), and separate typed
`get_weather_alerts` backed by US NWS with explicit `success`/`unavailable`/`unsupported` status,
coverage true/false/null, uncached two-request lookups, 2 MiB cap, and no all-clear on failure.
Both forecast tools add metric/imperial/auto units, richer Open-Meteo variables, offset-aware
timestamps, and provenance; all four successful results carry per-call `request_id`. Existing field
names remain while nullable `weather`/`weather_code`/direction/current `time` and offset timestamps
are documented schema changes. Offline tests stay deterministic and a separate manual live check is
recorded; docs/instructions/config/decision-log/version 0.5.0 are updated and owner keeps
merge/tag/publication. Main risks are DST boundary handling, alert status/ordering, unit metadata
drift, payload growth, log leakage, stale instructions, outbound guard bypass, and NWS egress/load.

## Why

The v0.4.0 hourly tool requests `forecast_days=1` and slices the first 12 entries, so a morning
request returns mostly elapsed hours from midnight; it also lacks daily forecasts, official alerts,
imperial units, offset-aware instants, provenance, and correlation. A 2026-12-22 evaluation at
09:53 local received only 00:00–11:00 and could not obtain a five-day outlook or the active Flood
Watch from the MCP server. A forecast response without an alert field cannot justify "no alerts".
Verified live provider contracts are in `notes.md`.

## What changes

- Expand catalog from two tools to four: fix rolling hourly selection with bounded `hours` (default
  12)/`units` (default metric), add `get_daily_weather(location, days=7, units="metric")`, and add
  `get_weather_alerts(location)`.
- Use resolved-timezone instants, explicit metric/imperial/auto units with `unit_system`, and
  documented Open-Meteo current/hourly/daily variables with numeric `weather_code`.
- Add offset-aware timestamps, UTC `retrieved_at`, current-condition age, fixed provenance fields,
  and per-call `request_id` in all four successful results; document nullable-weather/time and
  timestamp changes.
- Update instructions/docs/config/client/examples, project decision log, version to 0.5.0, offline
  tests, and manual live/output-size record.

### Non-goals

- International alerts, station observations, thunderstorm probability, arbitrary `start_time` or
  historical forecasts, voice formats, or a compact output format.
- Reopening the completed kit upgrade or changing HTTP auth/gateway behavior.
- Alert caching, polling, tags, merges, or publication (owner-owned).

## Terms

- **Horizon**: requested rolling hourly count (`hours`, default 12, next local boundary onward) or
  daily count (`days`, default 7, starting today's local date).
- **Unit system**: effective `metric` or `imperial` returned as `unit_system`.
- **Daily record**: one local date with Open-Meteo daily aggregates; today may include earlier hours
  and daily code is the day's most severe forecast condition.
- **Alert status**: typed `success`, `unavailable`, or `unsupported`; only `success` with a list
  (empty allowed) supports "no active alerts".
- **Coverage**: NWS point support verified by `GET /points/{latitude},{longitude}` (comma-separated,
  no spaces) for alerts carried by `GET /alerts/active?point=latitude,longitude`. `coverage` is
  always present with `provider: "NWS"`, `scope: "US National Weather Service active alerts by
  point (county and forecast zones); not exhaustive of all official products"`, and
  `supported: bool | null`: true when `/points` verified support (even if alerts retrieval later
  fails), false only for a valid NWS Problem Details `InvalidPoint` 400/404, null when `/points`
  could not be verified. Alerts response `timezone: str | None` resolves from valid IANA location
  timezone or `/points` `properties.timeZone`; null when unresolved and never prevents the required
  `unsupported` classification.
- **NWS / Problem Details / InvalidPoint / WMO code**: NWS is `api.weather.gov`; Problem Details is
  its RFC 7807-style JSON error body; `InvalidPoint` is the unsupported-point error type; WMO code
  is Open-Meteo's numeric weather code mapped to concise labels. NWS source keys include `cwa`
  (office), `forecastZone`, `county`, `areaDesc`, `instruction`, `senderName`, `web`, and `@id`.
- **Provenance**: fixed top-level fields `current_source` = `"Open-Meteo model estimate (not a
  station observation)"` (forecast/hourly only), `forecast_source` = `"Open-Meteo model forecast"`,
  alert `provider: "NWS"` + `coverage` labels; no station, model-run, or observation IDs are
  invented.
- **Correlation ID**: opaque per-call ID in all four successful structured results and correlated
  logs; kit error envelopes remain unchanged and omit it.
- **Eager/dynamic discovery**: kit modes; eager lists all four tools directly (default per
  ADR-0001); dynamic exposes `search_tools`/`call_tool`/`get_instructions` and dispatches all four.
- **Error taxonomy / `LocationRequest` / `ToolError`**: kit codes `invalid_arguments`, `tool_error`,
  `internal_error`; a `ToolError` without cause maps to `tool_error`, unexpected errors to
  `internal_error`; `LocationRequest` is the shared Pydantic validation base in
  `mcp_weather/shared/models.py`.
- **`LocationInfo` / geocoding cache**: validated Pydantic model in `mcp_weather/shared/models.py`;
  complete `LocationData` records validate through it before memory/Redis cache reads/writes;
  legacy entries may lack `country_code` or timezone ("auto").
- **Middleware / outbound guard / `caplog`**: FastMCP middleware returned by
  `WeatherMCPServer.create_middleware()` wraps tool calls; `tests/conftest.py` autouse guard patches
  module `ClientSession` bindings (self-tested in `tests/test_outbound_guard.py`); `caplog` is
  pytest's logging fixture and tests inspect `LogRecord` text and extra attributes.
- **Review profile/lenses**: `docs/reviews/README.md` `small` profile runs contract lens in
  implementation review; issue-requested failure/scope lenses are recorded as owner request in
  `reviews.md` and freshly saved reports are required before done.
- **ADR-0002 / ADR review**: ADR-0002 requires provider failures to raise fixed safe `ToolError`
  and malformed provider payloads to map to `internal_error`; alert availability deliberately
  departs; accepted ADRs are never edited, and plan close records whether new ADRs supersede them.
- **`mcp-service-kit` / `ci-ok`**: base server/CLI/config, output-schema validation, and
  error-envelope kit; `ci-ok` is the repository's required aggregate CI check.
- **`notes.md`**: the plan folder's required evidence/mechanics input for implementation.

## Requirements

### R1 · Rolling hourly forecast returns upcoming local instants

`get_hourly_weather` returns the next requested local hours (default `hours=12`) in the resolved location's timezone, never historical periods; malformed core provider structure fails, shorter value arrays yield nulls, and valid short/empty time lists return fewer/zero entries without fabricating.
- **Given** frozen local 10:30 and `hours=12`, **when** hourly epochs include 10:00, **then** the response contains 11:00–22:00 with no elapsed periods.
- **Given** frozen local time exactly 10:00 or 23:30, **when** `hours=12` is requested, **then** the horizon starts at 10:00 or crosses the next local date at 23:30 with offsets.
- **Given** fractional offsets, spring-forward skipped hours, or fall-back repeated hours, **when** serialized, **then** the boundary is the smallest absolute local-hour instant at or after now, timestamps are ordered with correct IANA offsets, exact count is preserved, and no timestamp is fabricated/duplicated.
- **Given** `hours` omitted or 1-48, **when** called, **then** it defaults to 12 or accepts valid bounds; invalid types/out-of-range/`units` are rejected as `invalid_arguments`.
- **Given** shorter value arrays, malformed core, or short/empty `hourly.time`, **when** parsed, **then** missing value indexes yield null, missing/non-object `current` or missing/non-list/wrong-type `hourly.time` fails `internal_error`, and a valid short/empty hourly time returns fewer/zero future entries without fabricating (old `{}` empty-forecast test becomes malformed).

### R2 · Units are explicit, validated, and exposed

Both forecast tools accept `units` in `metric`, `imperial`, or `auto`, default to metric, and report the effective `unit_system` with canonical display units.
- **Given** no `units`, **when** hourly or daily is called, **then** metric is used.
- **Given** explicit units or `auto`, **when** called, **then** temperatures/feels-like/humidity/wind/gusts/precipitation/snowfall/snow-depth and daily aggregates use °C/km/h/mm/cm/m or °F/mph/in/in/ft, raw provider metadata is validated against expected `°C/°F`, `km/h/mp/h`, `mm/inch`, `cm/inch`, `m/ft`, provider floats are not rounded, and codes/directions/percentages stay independent.
- **Given** `auto` and a US location, **when** called, **then** imperial is used; non-US or unknown country uses metric; a legacy country-name US fallback uses imperial; location alone never selects units without `auto`.
- **Given** invalid enum, metadata mismatch, or null measurements, **when** called, **then** invalid enums are rejected, mismatch fails `internal_error` without relabeling, and nulls stay null with expected units.

### R3 · Daily forecasts are typed, chronological, and bounded

`get_daily_weather(location, days=7, units="metric")` returns one local calendar record per day; date labels use provider request-time fixed offset while sunrise/sunset use IANA conversion.
- **Given** `days` 1-16 (default 7), **when** data is available, **then** records include local `date`, weather/code, min/max temperature and feels-like, max precipitation probability, precipitation total, max wind/gusts, dominant wind direction, sunrise/sunset, and max UV index in requested units.
- **Given** invalid horizons/enums or missing daily values, **when** called/serialized, **then** bad inputs are rejected safely and missing measurements stay null (never zero/clear skies).
- **Given** short value arrays, malformed daily core (`daily` missing/non-object or `daily.time` missing/non-list/wrong-type epochs), or valid short `daily.time`, **when** parsed, **then** shorter value arrays yield nulls, malformed core fails `internal_error`, valid short time returns fewer records without fabricating, and provider fixed-offset daily window/DST limitation is documented.

### R4 · Current/hourly records expose documented weather variables

Current and hourly records include documented Open-Meteo variables while preserving existing field names and null/missing semantics; nullable `weather`/`weather_code`/direction and missing `current.time` replace old defaults.
- **Given** documented variables, **when** mapped, **then** records include `weather_code`, feels-like, humidity, wind direction degrees/cardinal, gusts, cloud cover, UV index (current and hourly), rain/showers/snowfall, hourly snow depth, and `is_day` when provided.
- **Given** missing values or unknown WMO codes, **when** serialized, **then** measurements stay null, missing `weather_code`/`weather` are null, unknown non-null code keeps numeric `weather_code` with `Unknown (<code>)`, missing direction fields are null (never `N`), and missing current time yields null `time`/`current_age_seconds` (wrong-type time is malformed).
- **Given** precipitation fields, **when** presented, **then** provider rain/showers/snowfall and snow depth stay distinct from liquid-equivalent precipitation and no precipitation type is inferred from total precipitation/temperature.

### R5 · Alert results expose verified availability status

`get_weather_alerts(location)` returns validated/geocoding errors first as `tool_error`; only successful location resolution proceeds to NWS status/coverage results.
- **Given** `/points` verifies support and `/alerts/active` returns alerts or empty list, **when** called, **then** `status` is `success`, `alerts` is a list, `coverage.supported` is true, and `timezone` is resolved IANA/NWS or null.
- **Given** `/points` verifies support then `/alerts/active` times out, errors, is malformed, or exceeds response cap, **when** called, **then** `status` is `unavailable`, `alerts` is null, and `coverage.supported` stays true.
- **Given** `/points` times out/errors/is malformed/over cap or returns other 400/404, **when** called, **then** `status` is `unavailable`, `alerts` is null, and `coverage.supported` is null.
- **Given** valid NWS `InvalidPoint` Problem Details 400/404, **when** called, **then** `status` is `unsupported`, `alerts` is null, `coverage.supported` is false, and response timezone may be null.
- **Given** invalid location/geocoding failure, **when** called, **then** existing structured `tool_error` remains before NWS calls; alerts never share forecast/cache TTL and repeated calls hit provider again with geocoding cache unchanged.
- **Given** forecast responses, **when** inspected, **then** they contain no alert claim or derived official alert and instructions forbid using them to justify "no alerts".

### R6 · Alert records preserve authority and deterministic ordering

Active alerts preserve official fields/wording, unknown classifications, and future-onset watches.
- **Given** polygon/non-polygon alerts, **when** mapped, **then** `id` (`properties.id` else `feature.id`), event, severity, urgency, certainty, headline, description, `instruction`, `area_desc`, `status`, `message_type`, sent/effective/onset/ends/expires, `sender_name`, `source_url` (`web`), and `source_id` (`@id` else feature id) are preserved without truncation.
- **Given** future-onset watch with `expires` distinct from `ends`, **when** returned, **then** it is retained and both remain distinct; no end time is invented.
- **Given** unknown/missing classifications, **when** sorted, **then** output preserves originals and sort key is `(severity_rank, urgency_rank, id_missing, id_casefold, provider_index)`; severity ranks case-insensitively Extreme=0, Severe=1, Moderate=2, Minor=3, Unknown=4 (missing/null/empty/"unknown" variants rank 4; other strings rank after known casefold); urgency ranks case-insensitively Immediate=0, Expected=1, Future=2, Past=3, Unknown=4 (missing/null/empty/"unknown" variants rank 4; other strings after known casefold); missing/None `id` sorts after non-null, then provider index.
- **Given** upstream alert response over 2 MiB, **when** received, **then** result is `unavailable` with null alerts; alerts under cap retain every provider alert without truncation; ordering retains every alert.

### R7 · NWS alerts use documented coverage, headers, failure semantics, and bounds

The alert provider verifies NWS point coverage and calls NWS with documented headers, overall bounds, and strict failure classification.
- **Given** alert lookup, **when** requests are sent, **then** `/points/{latitude},{longitude}` gates coverage and `/alerts/active?point=latitude,longitude` is queried with `User-Agent` (`WEATHER_NWS_USER_AGENT`), `Accept: application/geo+json`, per-request total/connect timeouts 10s/5s, overall deadline 15s, and 2 MiB response cap; both endpoints receive the same headers/timeouts.
- **Given** `/points` returns 400/404 with valid NWS Problem Details `InvalidPoint`, **when** classified, **then** status is `unsupported`; gateway/proxy/malformed 400/404 or network/timeout/5xx/malformed coverage/alerts are `unavailable` with null alerts and no all-clear.
- **Given** any location, **when** coverage is decided, **then** it never uses country-name shortcuts, forecast-zone-only queries, or alert derivation from forecast codes.

### R8 · Timestamps, provenance, and correlation are explicit

Forecast and alert results expose unambiguous instants and provenance; all four successful results expose correlation without leaking secrets or raw upstream bodies.
- **Given** frozen clocks across timezones/DST/midnight/fractional offsets, **when** serialized, **then** instants use RFC 3339 with explicit offset or UTC `Z`, date-only daily values stay local ISO dates, and no constant offset is appended across DST.
- **Given** forecast/alert results, **when** inspected, **then** `retrieved_at` (UTC), current model `time`, hourly valid times, alert sent/effective/onset/ends/expires, and `current_age_seconds` have distinct semantics; missing/future current time yields null age and wrong-type time is malformed.
- **Given** provenance fields, **when** inspected, **then** `current_source` is fixed `"Open-Meteo model estimate (not a station observation)"`, `forecast_source` is fixed `"Open-Meteo model forecast"` (daily has no `current_source`), alerts expose `provider: "NWS"` and fixed `coverage` labels, and no station/model/generation IDs are invented.
- **Given** results and logs, **when** a call completes, **then** all four successful results and correlated logs carry one per-call `request_id`; kit error envelopes stay unchanged and omit it; raw upstream bodies/secrets are never logged; tests inspect `caplog.records` and all record extra values for sentinel absence and returned IDs, with two calls differing and dynamic inner logs reusing outer ID.

### R9 · Instructions, docs, and release cover the contract

Model-visible instructions, docs, decision log, and v0.5.0 release metadata describe the four-tool contract and safety semantics.
- **Given** hourly/daily/alert/server instructions and `service_description`, **when** read, **then** hourly/daily/alert/server items require `get_weather_alerts` for warnings/safety/briefings, explain status/coverage semantics, and forbid claiming safety solely from no returned alerts; geocoding instructions document `request_id`; `tests/test_docs.py` asserts this wording and stale patterns (old two-tool catalog/launch paths/version refs/module READMEs/compose).
- **Given** documentation/examples/version metadata, **when** inspected, **then** README/QUICKSTART/config reference/client/docs/examples/compose/Kubernetes refs are updated, `docs/decision-log.md` records the ADR-0002 interface departure/qualification, and version metadata is 0.5.0 with no stale patterns.
- **Given** eager/dynamic modes, **when** listing/calling tools, **then** eager exposes exactly `geocode_location`, `get_hourly_weather`, `get_daily_weather`, `get_weather_alerts`; dynamic exposes `search_tools`/`call_tool`/`get_instructions`, finds/calls all four, and keeps eager default.

### R10 · Offline verification, manual live record, and delivery are complete

Deterministic tests stay offline; a separate manual live check and reproducible fixture-backed output-size record document runtime behavior.
- **Given** test suite, **when** run, **then** deterministic tests cover R1-R9, malformed 200 JSON/content-type for forecast and geocoding, short/empty hourly time, DST fold/skip exact counts, unit mismatch, nullable values, log redaction including record `extra`, correlation, no-cache call count, oversized/multi-alert payloads, outbound-guard alert bindings, and alert error codes with no live dependency.
- **Given** manual check at `docs/demos/2026-12-22-forecast-alerts-units/README.md`, **when** recorded, **then** it states Result, Machine, Versions, Who ran it, Commands, and Observations for rolling hourly, daily, units/auto, variables, timezone/offset/provenance/request ID, and NWS weather alerts where available; live provider data is never deterministic test input.
- **Given** output-size measurement, **when** recorded, **then** v0.4.0 from its tag/commit in a temporary worktree/venv and the new version both call the same frozen local Open-Meteo fixture (same location/time/fixture, reproducible commands), serialized `structuredContent` uses `json.dumps(structuredContent, separators=(",", ":"), ensure_ascii=False)` encoded UTF-8 for hourly `hours=12` with bytes/ratio (budget ≤4× v0.4.0; larger requires trimming/justification), plus fixture-backed multi-alert mapped payload and oversize behavior, no compact format.
- **Given** delivery, **when** reviews/PR complete, **then** profile-based contract review runs, issue-requested failure/scope lenses are recorded in `reviews.md` per `docs/reviews/README.md`, fresh reports are saved, and `github-pr` prepares a PR linked `Closes #7` after owner confirmation; merge/tag/publication stay owner-only.

## Decisions

### D1 · Use absolute local-hour boundaries, `forecast_hours`, and malformed-core errors

Request `forecast_hours=hours+1`, `timeformat=unixtime`, and `timezone=<location IANA>` or `auto` when legacy cache timezone is `"auto"`; validate Open-Meteo response IANA timezone after response, then compute boundary. Boundary algorithm: `offset = tz.utcoffset(now)`, `floor_local = floor((now_utc + offset) / 3600) * 3600`, `candidate_utc = floor_local - offset`; if `candidate_utc < now_utc`, add one absolute hour (3600s). This is the smallest absolute local-hour instant at or after now, handling fractional offsets, skipped spring-forward hours, and repeated fall-back folds; request `hours+1`, filter provider epochs from boundary, serialize with `zoneinfo`, keep exact count. Daily labels use request-time `utc_offset_seconds`; sunrise/sunset use IANA conversion. Core structures (`current` object, `hourly.time` list of numeric epochs) missing/wrong-type -> `internal_error`; shorter value arrays -> null; valid short/empty `hourly.time` -> fewer/zero entries. Rejected: `forecast_days=1` slicing, wall-clock boundary add, naive local strings, `zoneinfo` daily labels. Details: notes.md#d1

### D2 · Separate alert provider with explicit status, ordering, bounds, and no cache

`WeatherAlertsService` in `mcp_weather/weather_alerts_service.py` reuses geocoding and injected UTC clock. Location/geocoding errors keep `ToolError` before NWS calls. NWS outcomes: valid `/points` 400/404 `InvalidPoint` Problem Details -> `unsupported`, coverage `provider: "NWS"`, fixed `scope`, `supported: false`, alerts null, timezone may be null; `/points` failure/malformed/other HTTP/network/timeout/oversize -> `unavailable`, supported null; supported points + alerts success -> `success`, list, supported true; supported points + alerts failure/malformed/oversize -> `unavailable`, null, supported true. Never cache alerts; preserve every alert under the 2 MiB upstream cap, map fields once (no raw geometry), keep both `source_url` and `source_id`, sort by severity/urgency ranks (case-insensitive known values; missing/null/empty/"unknown" variants rank Unknown; other after known casefold) then `id_missing`, `id_casefold`, provider index; preserve originals and future onsets. Rejected: derived alerts, geocoding-TTL caching, empty success (`alerts: []`) for failures/unsupported, truncation. Details: notes.md#d2.

### D3 · Validate provider unit metadata and map canonical display units

`UnitChoice`/`UnitSystem` profiles validate raw provider metadata (`°C`/`°F`, `km/h`/`mp/h`, `mm`/`inch`, `cm`/`inch`, `m`/`ft`) before mapping canonical display units (`°C`/`°F`, `km/h`/`mph`, `mm`/`in`, `cm`/`in`, `m`/`ft`); provider float values are not rounded; percentages/directions/UV stay independent. `auto` is explicit: US `country_code == "US"` or normalized legacy country name (`United States`, `United States of America`, `USA`) -> imperial, else metric. Legacy missing/"auto" timezone: forecast/daily send `timezone=auto` and use response timezone; alerts use `/points` `timeZone` (nullable when unsupported/unresolved). Metadata mismatch -> malformed provider (`internal_error`), never relabeled. Rejected: blind relabeling, host conversion, implicit auto. Details: notes.md#d3

### D4 · Keep legacy names/aliases additive and document schema changes

Preserve existing JSON names; add `unit_system`, `requested_hours`, `request_id`, `weather_code`, `is_day`, current/hourly `uv_index`, fixed provenance strings (`current_source`, `forecast_source`), and alert/coverage models. Nullable `weather`/`weather_code`/direction/current `time` and offset timestamps are documented schema changes; alert `timezone` is nullable when unresolved. Keep legacy `ForecastRequest` unchanged/deprecated (days 1-7) for import compatibility and use new `DailyWeatherRequest` (days 1-16). `GeocodingResponse` adds only `request_id`; kit error envelopes stay unchanged and omit `request_id`. Alert coverage maps `office` <- `cwa`, `forecast_zone` <- `forecastZone`, `county` <- `county`; alerts map `instruction`, `area_desc`, `message_type`, `sender_name`, `source_url` <- `web`, `source_id` <- `@id` else feature id, `id` <- `properties.id` else feature id. Rejected: renaming existing fields or returning raw provider arrays.

### D5 · Correlate with middleware, sanitize logs, and verify log records

Add per-call UUID middleware via `WeatherMCPServer.create_middleware()`; outer `call_tool`/proxy enters scope, inner tool reuses it, direct service calls create fallback; response/log helpers read the same ID. Update existing hourly/geocoding tool-handler logs and forecast/geocoding/alert provider logs to use correlated helpers; remove raw upstream-body logging. Tests inspect `caplog.records` and all extra record attributes for sentinel absence and returned IDs; dynamic logs reuse outer ID; two calls differ. Rejected: client-controlled MCP IDs only, `caplog.text`-only checks.

### D6 · Map documented Open-Meteo variables and preserve null semantics

Request documented current/hourly/daily variables only, map to shared models (`WindDirection`, measurements), keep `wind_speed`/`weather`; missing `weather_code`/`weather`/direction/time -> null; unknown non-null code -> numeric code + `Unknown (<code>)`. One parameterized `_fetch_weather` helper in `mcp_weather/weather_service.py` serves hourly and daily for error mapping, decode-outside-network handling (`ContentTypeError` -> `internal_error`), unit metadata, sanitized correlation logs; apply the same decode fix in `mcp_weather/geocoding_service.py`. Use provider rain/showers/snowfall and hourly snow depth (`m`/`ft`; current request omits snow_depth); no precipitation-type inference. Rejected: duplicate aliases, raw arrays, temperature/precip inference.

### D7 · Signature bounds/enums, precedence, failure taxonomy, and ADR disposition

Use `Annotated` bounds (`hours` 1-48 default 12, `days` 1-16 default 7) and `Literal` units so FastMCP emits `invalid_arguments`; request models inherit shared `LocationRequest` and emit `ToolError("Invalid location")` before provider calls. Forecast/geocoding provider failures keep fixed `ToolError`/`from None`; malformed 200 JSON/content-type for forecast/geocoding (`ContentTypeError`) and malformed internal core data map to `internal_error`; alert validation/geocoding failures keep `tool_error`; only valid NWS invalid-point Problem Details -> `unsupported`; alert provider failure/malformed/oversized/coverage failure -> typed `unavailable` with null alerts. Record ADR-0002 departure in `docs/decision-log.md` during phase 3 implementation (qualifying existing project row); at close, ADR review decides a superseding ADR for alert availability. Rejected: relabeling malformed 200 as provider `ToolError`, raising `ToolError` for alert provider outages. Details: notes.md#d7.

### D8 · NWS configuration, timing, version, and owner-only delivery

`WeatherAPIConfig` adds independent `nws_alerts_url` (`WEATHER_NWS_ALERTS_URL`, default `https://api.weather.gov/alerts/active`), `nws_points_url` (`WEATHER_NWS_POINTS_URL`, default `https://api.weather.gov/points`), and `nws_user_agent` (`WEATHER_NWS_USER_AGENT`, default derived from package version `mcp-weather/{version}` with repository URL). Both endpoints send `User-Agent` + `Accept: application/geo+json`, per-request total/connect 10s/5s timeouts, one overall 15s deadline, 2 MiB response cap. Bump to 0.5.0, relock with `uvx --from uv==0.13.5 uv lock` (add command to docs/AGENTS if missing), update docs/examples/egress/load notes; open one PR via `github-pr` linked `Closes #7` after owner confirmation; owner merges/tags/publishes. Rejected: country-name checks, forecast-zone-only queries, unversioned delivery. Details: notes.md#d8.

## Assumptions

- Additive fields and nullable `weather`/`weather_code`/direction/current `time`, alert `timezone`, and offset timestamps are documented schema changes; existing field names stay.
- `request_id` is added to all four successful results and correlated logs; kit error envelopes remain unchanged and omit it.
- `LocationData` gains optional validated `country_code`; legacy missing country/timezone "auto" resolves via country-name fallback and provider/NWS timezone metadata; malformed records fail validation.
- NWS `/points` valid invalid-point Problem Details -> `unsupported`; transport/5xx/timeout/malformed/oversized/other 400/404 -> `unavailable`; alerts always fresh; `coverage.supported` true/false/null as Terms; alert `timezone` nullable when unresolved.
- ADR-0001 remains in force for eager discovery (catalog now four tools); accepted ADRs are not edited; alert availability departure recorded in decision log and closed at ADR review.
- Live weather/alert presence is not asserted; live probes in notes d1/d2 are pre-plan evidence, distinct from the manual demo record.

## Risks

- DST/fixed-offset boundary drift -> absolute-time boundary algorithm, frozen fold/skip/fractional tests, documented daily limitation.
- Alert outage/unknown geography misread as no alerts -> separate service, strict status/coverage fixtures, instruction content tests.
- Unit metadata drift or relabeling -> validation, canonical mapping, no rounding, metric/imperial/mismatch tests.
- Payload growth/context limits -> bounded variables, 2 MiB provider cap/oversize->unavailable, multi-alert fixture, reproducible ≤4x hourly comparison.
- Correlation/error leakage -> UUID only, raw-body log removal in providers/tools, `caplog.records`/extra tests.
- Network-reaching/flaky tests -> autouse outbound guard extended to new alert modules, provider fakes, fixture-backed comparisons.
- Docs/instructions/version drift -> content/stale/version/lock tests, per-phase clean-checkout checks.
- Egress/load uncertainty -> rollout documents `api.weather.gov` egress and two uncached requests per alert call.

## Rollout & rollback

No data/cache migration: geocoding entries stay compatible; alerts not cached. Operators must allow outbound HTTPS to `api.weather.gov` (or configured URLs/proxies); each alert call makes two uncached NWS requests (`/points` + `/alerts/active`), so egress-restricted deployments yield `unavailable` and callers should expect upstream rate-limit/load. Run documented AGENTS checks from a clean checkout before each phase's first implementation review. All phases go on the issue branch and open a PR linked `Closes #7` via `github-pr`; owner merges after `ci-ok`, tags `v0.5.0`, and lets Docker publish. Rollback reverts the PR merge through a PR behind `ci-ok` and restores any deployment refs; no data rollback. Update `AGENTS.md` status on close.

## Open questions

- None

## Impact

- Packages/directories: `mcp_weather/` (config, server, services, `shared/`, `features/{hourly_weather,daily_weather,weather_alerts,geocoding}/`), `tests/`, `tools/`, `docs/plans/`, `docs/demos/`, `docs/reviews/`, `docs/decision-log.md`, `README.md`, `QUICKSTART.md`, `AGENTS.md`, `pyproject.toml`, `uv.lock`, `compose.yaml`, example READMEs.
- Data: geocoding cache adds optional `country_code`; no alert cache or migration.
- Jobs/APIs: four MCP tools; `get_hourly_weather`/`get_daily_weather` Open-Meteo, `get_weather_alerts` NWS `/points` + `/alerts/active`; `WEATHER_NWS_*` config; no background jobs.

## Links

- [Issue #7](https://github.com/geosp/mcp-weather/issues/7)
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

- 2026-12-22 · Design review rounds 1-3 fixes applied; plan remains `changes-requested` pending owner-authorized round 4 re-review.
- 2026-12-22 · D7: alert provider failures/malformed/oversized responses return typed `unavailable` with null alerts, deliberately extending ADR-0002; record in `docs/decision-log.md`, keep ADR-0002 for other providers, and let close ADR review create a superseding ADR if needed.
