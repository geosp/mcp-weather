---
phase: 1
title: Shared foundations and rolling hourly forecast
status: draft
branch: null
base: null
delivers: [R1, R4]
design_review: { status: changes-requested, rounds: 2, last: 2026-12-22 }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 01 · Shared foundations and rolling hourly forecast

## Goal

Shared time, unit, provenance, validation, and correlation components exist; `get_hourly_weather`
returns upcoming rolling hours from the resolved timezone with units, rich documented variables,
offset-aware timestamps, provenance, correlation, safe logs, and offline tests/instructions.

## Tasks

### 1. Shared foundations

- [ ] 1.1 Add shared unit choice/system enums and unit profile validation/display mapping, `auto`
  country resolution, timestamp formatting (RFC 3339 offset/UTC `Z`, fixed-offset daily date
  labels), injected UTC clock support, `WindDirection`, and request correlation ContextVar/helper
  (D1, D3, D5). Add optional `country_code` to `LocationData` validated through `LocationInfo`,
  copy it from geocoding provider results, keep legacy cache compatibility, and test malformed
  cache records and `to_dict`/`from_dict` round-trips (D3, D4). Verify: focused unit tests for
  metric/imperial/auto mapping (US/non-US/unknown fallback), legacy/malformed cache entries,
  timestamp formatting, and direct-call correlation fallback.
- [ ] 1.2 Extend current/hourly/response models additively: `weather_code`, `is_day`, current and
  hourly `uv_index`, cloud cover, hourly feels-like/humidity, wind direction/gusts, rain/showers/
  snowfall/snow-depth, `unit_system`, requested horizon, `retrieved_at`, `current_age_seconds`,
  current/forecast provenance, and `request_id`; make missing `weather`/`weather_code` and wind
  direction nullable as specified in D4/D6, keeping existing field names and labels (R4, D4, D6).
  Keep `mcp_weather/models.py` compatibility re-exports canonical (include new shared models).
  Verify: model/schema/export identity tests, including nullable missing-value cases.

### 2. Hourly service, tool, and logs

- [ ] 1.3 Update `WeatherService` to request documented current/hourly variables with
  `forecast_hours=hours+1`, `timeformat=unixtime`, resolved timezone, and validated unit options;
  select future epochs from the injected clock's next local boundary, serialize with `zoneinfo`,
  treat missing/non-list `current` or `hourly.time` as malformed (`internal_error`), keep shorter
  value arrays as nulls, replace the old empty-forecast expectation, validate unit metadata
  (mismatch test), compute current age with null for missing/future timestamps, and add provenance/
  request ID; remove raw upstream-body logs and use correlated logging in WeatherService and
  GeocodingService; keep existing provider error mapping with `from None` (R1, R4, D1, D3, D4, D5,
  D6, D7). Verify: provider tests cover 10:30/10:00/23:30/fractional/DST fixtures, short vs
  malformed core data, unit mismatch/internal_error, current-age null/future, enriched fields,
  timestamp offsets, and `caplog` sentinel redaction/correlation.
- [ ] 1.4 Add `hours: Annotated[int, Field(ge=1, le=48)] = 12` and
  `units: Literal["metric", "imperial", "auto"] = "metric"` to `get_hourly_weather`, mirror in its
  request model, register correlation middleware via `WeatherMCPServer.create_middleware()`, add
  `request_id` to geocoding tool response, and keep location validation/provider errors compatible
  (R1, D4, D5, D7). Verify: in-process eager/dynamic contract tests validate output schema/fields,
  invalid bounds/enums (`invalid_arguments`), existing error codes, request IDs (two calls differ,
  dynamic inner reuses outer ID), and cross-provider correlation; update geocoding instructions
  for `request_id`.
- [ ] 1.5 Update `features/hourly_weather/instructions.md` for `hours`/`units`/`auto`, rolling
  upcoming horizon, offset-aware timestamps, model-derived current conditions, provenance, null/
  missing behavior, and native interval semantics; keep existing guidance concise (R9 part). Verify:
  add the instruction path to `tests/test_docs.py` `LAUNCH_DOCS`, update README structure if
  needed, and run doc tests/checks.

## Rollout

None beyond the plan's Rollout & rollback.
