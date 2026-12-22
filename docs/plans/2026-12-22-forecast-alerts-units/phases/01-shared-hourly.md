---
phase: 1
title: Shared foundations and rolling hourly forecast
status: draft
branch: null
base: null
delivers: [R1, R2, R4, R8]
design_review: { status: none, rounds: 0, last: null }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 01 · Shared foundations and rolling hourly forecast

## Goal

Shared time, unit, provenance, and correlation components exist; `get_hourly_weather` returns the
upcoming rolling hours from the resolved timezone with units, rich documented variables, explicit
timestamps, provenance, and request correlation, with offline tests and updated instructions.

## Tasks

### 1. Shared foundations

- [ ] 1.1 Add shared modules for unit choice/system enum and unit profile validation/display
  mapping, `auto` country resolution, timestamp formatting (RFC 3339 offset/UTC `Z`, daily
  fixed-offset date labels), injected UTC clock support, and request correlation ContextVar/helper
  (R2, R8, D1, D3, D5). Add optional `country_code` to `LocationData` with legacy default and
  `WindDirection` shared model; keep existing `Measurement`/`WindData` fields with optional
  `WindData.gust_speed` (R4, R8, D4). Verify: focused unit tests for metric/imperial/auto mapping
  (US/non-US/unknown fallback), legacy cache record, timestamp formatting, and direct-call
  correlation fallback.
- [ ] 1.2 Extend current/hourly/response models additively: `weather_code`, `is_day`,
  cloud cover, hourly feels-like/humidity, wind direction/gusts, UV index,
  rain/showers/snowfall/snow-depth, `unit_system`, requested horizon, `retrieved_at`,
  `current_age_seconds`, current/forecast provenance, and `request_id`; keep all existing field
  names and labels (R1, R2, R4, R8, D4, D6). Keep `mcp_weather/models.py` compatibility
  re-exports canonical. Verify: model/schema tests and export identity test pass.

### 2. Hourly service and tool

- [ ] 1.3 Update `WeatherService` to request documented current/hourly variables with
  `forecast_hours=hours+1`, `timeformat=unixtime`, resolved timezone, and validated unit options;
  select future epochs from the injected clock's next local boundary, convert with `zoneinfo`,
  preserve nulls on short arrays, validate unit metadata, compute current age (null when unknown/
  future), provenance, and request ID; keep existing provider error mapping with `from None` and
  malformed payloads on `internal_error` (R1, R2, R4, R8, D1, D3, D6, D7). Verify: provider tests
  cover 10:30/10:00/late-night/fractional/DST fixtures, short/malformed data, units, enriched
  fields, timestamp offsets, and error classification.
- [ ] 1.4 Add `hours: Annotated[int, Field(ge=1, le=48)] = 12` and
  `units: Literal["metric", "imperial", "auto"] = "metric"` to `get_hourly_weather`, mirror in
  its request model, register correlation middleware through `WeatherMCPServer.create_middleware()`,
  add `request_id` to geocoding tool response, and keep location validation/provider errors
  compatible (R1, R2, R8, D5, D7, D4). Verify: in-process eager/dynamic contract tests validate
  output schema/fields, invalid bounds/enums, existing errors, and request IDs.
- [ ] 1.5 Update `features/hourly_weather/instructions.md` for `hours`/`units`/`auto`,
  rolling upcoming horizon, offset-aware timestamps, model-derived current conditions, provenance,
  null/missing behavior, and native interval semantics; keep existing guidance concise (R9 part).
  Verify: doc tests/checks pass and `README.md` doc-scan list includes the updated instructions.

## Rollout

None beyond the plan's Rollout & rollback.
