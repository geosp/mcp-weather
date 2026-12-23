---
phase: 1
title: Shared foundations and rolling hourly forecast
status: draft
branch: null
base: null
delivers: [R1, R4]
design_review: { status: changes-requested, rounds: 5, last: 2026-12-22 }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 01 · Shared foundations and rolling hourly forecast

## Goal

Shared time, unit, provenance, validation, and correlation components exist; `get_hourly_weather`
returns the upcoming rolling hours in the resolved timezone with rich documented fields, offset-aware
timestamps, provenance, correlation, safe logs, and offline tests/instructions.

## Tasks

- [ ] 1.1 Add shared unit enum/profiles with canonical display mapping, `auto` resolution (US
  `country_code`/legacy country-name US -> imperial, else metric), timestamp formatting (RFC 3339
  offset/UTC `Z`, fixed-offset daily labels), injected UTC clock, `WindDirection`, and correlation
  ContextVar/helper (D1, D3, D5). Add optional validated `country_code` on `LocationData` via
  `LocationInfo`, copy provider mapping, legacy cache compatibility, and legacy timezone "auto"
  resolution helper (Open-Meteo response `timezone` / NWS `/points` `timeZone`); validate cached
  IANA timezone (`LocationInfo` accepts valid IANA or "auto"; invalid IANA normalizes to "auto") and test
  malformed/invalid-IANA cache and `to_dict`/`from_dict` round-trips (D3, D4). Verify: unit mapping (metric/imperial/auto/legacy
  US/non-US/unknown), cache/validation/timezone tests, timestamp formatting, direct-call correlation.
- [ ] 1.2 Extend current/hourly/response models additively: `weather_code`, `is_day`, current/
  hourly `uv_index`, cloud cover, feels-like/humidity, wind direction/gusts, rain/showers/snowfall/
  snow-depth, `unit_system`, pinned `requested_hours`, `retrieved_at`, `current_age_seconds` formula
  fixed provenance strings (`current_source`, `forecast_source`), and `request_id`; new `HourlyWeatherRequest(LocationRequest)` owns `hours` 1-48 default 12/`units` while legacy `ForecastRequest` remains unchanged/deprecated; make missing
  `weather`/`weather_code`/direction/current `time` nullable per D4/D6, keeping existing names.
  Keep compatibility re-exports canonical. Verify: model/schema/export tests, nullable missing and
  wrong-type time cases; authoritative field inventory matches notes.md#d4; keep legacy `ForecastRequest` unchanged/deprecated (1-7 days) for import
  compatibility while new `DailyWeatherRequest` owns 1-16 days.
- [ ] 1.3 Update `WeatherService`/shared fetch helper (parameterized `_fetch_weather` in
  `mcp_weather/weather_service.py` for hourly now and daily in phase 2): request documented current/hourly variables with `forecast_hours=hours+1`, `timeformat=unixtime`,
  resolved timezone, validated unit options; compute absolute local-hour boundary at/after injected
  now using corrected local-hour search (convert now to zone, floor local time, add 1 hour if elapsed, then advance minute-by-minute until local minute/second/microsecond zero), validate response IANA timezone generally (legacy
  "auto" requests timezone=auto), request `forecast_hours=hours+2` bounded buffer (max 50), default `hours=12`, filter epochs >= boundary, serialize with
  `zoneinfo`; decode JSON outside network exception mapping (`ContentTypeError`) in WeatherService
  and GeocodingService;
  missing/non-object `current` or missing/non-list `hourly.time` -> `internal_error`; shorter value
  arrays -> null; valid short/empty `hourly.time` -> fewer/zero entries; update old empty-forecast
  expectation; unit metadata validation/mismatch test; current age null for missing/future; remove raw
  upstream-body and `{e}` exception interpolation logs; use correlated fixed-message logging in
  WeatherService/GeocodingService; preserve fixed provider `ToolError`/`from None` mapping (R1, R4, D1, D3-D7).
  Verify: provider tests cover 10:30/10:00/23:30/fractional, US DST fold/skip exact counts and fractional-offset normal conversion (document fixed-offset provider limitation; no exotic fractional-DST exact-hour promise), short/empty hourly time lists, malformed core, 200
  ContentTypeError in forecast/geocoding, unit mismatch, current-age formula equal/missing/future/
  fractional, legacy timezone auto, enriched fields, offsets, caplog record/extra sentinel-body and
  sentinel-exception checks, plus updates to existing exact field-set/`_fetch_weather`/`_build_*`
  tests.
- [ ] 1.4 Add `hours: Annotated[int, Field(ge=1, le=48)] = 12` and
  `units: Literal["metric", "imperial", "auto"] = "metric"` to `get_hourly_weather`, mirror in new `HourlyWeatherRequest(LocationRequest)` (legacy `ForecastRequest` unchanged), register correlation middleware via
  `WeatherMCPServer.create_middleware()` with outer scope/inner reuse/fallback, add `request_id` to
  geocoding success response, edit `mcp_weather/features/geocoding/instructions.md` for request_id,
  update existing hourly/geocoding tool-handler logs to correlated fixed-message helpers, and keep location validation/provider errors compatible (R1, D4, D5, D7). Verify:
  in-process contract tests validate schema/fields, invalid bounds/enums (`invalid_arguments`),
  existing error envelopes unchanged/no `request_id`, request IDs differ per call and dynamic inner
  reuses outer ID, tool-handler caplog records correlate, and geocoding instructions document
  `request_id`.
- [ ] 1.5 Update `features/hourly_weather/instructions.md` for `hours` default 12/`units`/`auto`,
  rolling upcoming horizon, offset-aware timestamps, model-derived current conditions, provenance,
  null/missing behavior, and native interval semantics; keep existing guidance concise (R9 part).
  Verify: update README structure if needed; existing `tests/test_docs.py` `LAUNCH_DOCS` path
  already includes hourly instructions, run doc/stale checks.

## Rollout

None beyond the plan's Rollout & rollback; run AGENTS checks from a clean checkout before the first
implementation review.
