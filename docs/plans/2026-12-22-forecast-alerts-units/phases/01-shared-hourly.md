---
phase: 1
title: Shared foundations and rolling hourly forecast
status: in-progress
branch: feat/7-shared-hourly
base: 3a6494022b20259f0ccfd53c2d693fd792551073
delivers: [R1, R4]
design_review: { status: passed, rounds: 6, last: 2026-12-23 }
impl_review: { status: changes-requested, rounds: 1, last: 2026-12-23 }
approved: 2026-12-23
---

# Phase 01 · Shared foundations and rolling hourly forecast

## Goal

Shared time, unit, provenance, validation, and correlation components exist; `get_hourly_weather`
returns the upcoming rolling hours in the resolved timezone with rich documented fields, offset-aware
timestamps, provenance, correlation, safe logs, and offline tests/instructions.

## Tasks

- [x] 1.1 Add shared unit enum/profiles with canonical display mapping, `auto` resolution (US
  `country_code`/legacy country-name US -> imperial, else metric), timestamp formatting (RFC 3339
  offset/UTC `Z`, fixed-offset daily labels), injected UTC clock, `WindDirection`, and correlation
  ContextVar/helper (D1, D3, D5). Add optional `country_code` normalized to uppercase ISO 3166-1 alpha-2 or `None` on `LocationData` via
  `LocationInfo`, copy provider mapping, legacy cache compatibility, legacy timezone "auto"
  resolution helper (Open-Meteo response `timezone` / NWS `/points` `timeZone`), and tzdata
  dependency/CI check if system tzdata absent; validate cached
  IANA timezone (`LocationInfo` accepts valid IANA or "auto"; invalid IANA normalizes to "auto") and test
  malformed/invalid-IANA cache and `to_dict`/`from_dict` round-trips (D3, D4). Verify: unit mapping (metric/imperial/auto/legacy
  US/non-US/unknown), cache/validation/timezone tests, timestamp formatting, direct-call correlation.
- [x] 1.2 Extend current/hourly/response models additively: `weather_code`, `is_day`, current/
  hourly `uv_index`, cloud cover, feels-like/humidity, wind direction/gusts, rain/showers/snowfall/
  snow-depth, `unit_system`, pinned `requested_hours`, `retrieved_at`, `current_age_seconds` formula
  fixed provenance strings (`current_source`, `forecast_source`), and `request_id`; new `HourlyWeatherRequest(LocationRequest)` owns `hours` 1-48 default 12/`units` while legacy `ForecastRequest` remains unchanged/deprecated; make missing
  `weather`/`weather_code`/direction/current `time` nullable per D4/D6, keeping existing names.
  Keep compatibility re-exports canonical. Verify: model/schema/export tests, nullable missing and
  wrong-type time cases; authoritative field inventory matches notes.md#d4; keep legacy `ForecastRequest` unchanged/deprecated (1-7 days) for import
  compatibility while new `DailyWeatherRequest` owns 1-16 days.
- [x] 1.3 Update `WeatherService`/shared `_fetch_weather` helper in `mcp_weather/weather_service.py`
  (used by hourly now and daily in phase 2): request documented current/hourly variables with
  `forecast_hours=hours+2` (bounded buffer ≤50), `timeformat=unixtime`, resolved timezone, validated
  unit options; compute boundary per D1 (`local = now_utc.astimezone(tz)`, offset, floor local time,
  candidate UTC, add 1h if candidate < now, then advance minute-by-minute until local minute/second/
  microsecond zero), validate response IANA timezone generally (legacy "auto" requests
  timezone=auto), default `hours=12`, filter epochs >= boundary, serialize with `zoneinfo`; read
  provider body bounded inside network `(ClientError, TimeoutError)` mapping and decode JSON outside
  it so malformed 200 JSON maps to `internal_error` while body-read/network failures keep fixed
  provider `ToolError`/`from None` (same decode pattern in `mcp_weather/geocoding_service.py`);
  non-object top-level/`current`/`hourly` or missing/non-list/wrong-type `hourly.time` ->
  `internal_error`; shorter value arrays -> null; valid short/empty `hourly.time` -> fewer/zero
  entries; old empty-forecast test now expects malformed-provider failure; unit metadata
  validation/mismatch (`%`/`°`/UV when present) -> `internal_error`; current age null for missing/
  future per formula; remove raw upstream-body and `{e}` exception interpolation logs; use
  correlated fixed-message logging in WeatherService/GeocodingService (R1, R4, D1, D3-D7). Verify:
  provider tests cover 10:30/10:00/23:30/fractional, US DST fold/skip exact counts and
  fractional-offset normal conversion (document fixed-offset provider limitation; no exotic
  fractional-DST exact-hour promise), short/empty time lists, malformed core fixtures (non-object
  response/current/hourly and bad time), malformed 200 JSON/body-read ClientError distinction, unit
  mismatch, current-age formula, legacy timezone auto, enriched fields, offsets, caplog sentinel-body/
  sentinel-exception checks, plus updates to existing field-set/`_fetch_weather`/`_build_*` tests.
- [x] 1.4 Add `hours: Annotated[int, Field(ge=1, le=48)] = 12` and
  `units: Literal["metric", "imperial", "auto"] = "metric"` to `get_hourly_weather`, mirror in new `HourlyWeatherRequest(LocationRequest)` (legacy `ForecastRequest` unchanged), register correlation middleware via
  `WeatherMCPServer.create_middleware()` with outer scope/inner reuse/fallback, add `request_id` to
  geocoding success response, edit `mcp_weather/features/geocoding/instructions.md` for request_id,
  update existing hourly/geocoding tool-handler logs to correlated fixed-message helpers, and keep location validation/provider errors compatible (R1, D4, D5, D7). Verify:
  in-process contract tests validate schema/fields, invalid bounds/enums (`invalid_arguments`),
  existing error envelopes unchanged/no `request_id`, request IDs differ per call and dynamic inner
  reuses outer ID, tool-handler caplog records correlate, and geocoding instructions document
  `request_id`.
- [x] 1.5 Update `features/hourly_weather/instructions.md` for `hours` default 12/`units`/`auto`,
  rolling upcoming horizon, offset-aware timestamps, model-derived current conditions, provenance,
  null/missing behavior, and native interval semantics; keep existing guidance concise (R9 part).
  Verify: update README structure if needed; existing `tests/test_docs.py` `LAUNCH_DOCS` path
  already includes hourly instructions, run doc/stale checks.

## Rollout

None beyond the plan's Rollout & rollback; run AGENTS checks from a clean checkout before the first
implementation review.
