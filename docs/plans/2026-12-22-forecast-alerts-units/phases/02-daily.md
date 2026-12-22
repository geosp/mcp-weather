---
phase: 2
title: Daily forecasts
status: draft
branch: null
base: null
delivers: [R2, R3, R8]
design_review: { status: none, rounds: 0, last: null }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 02 · Daily forecasts

## Goal

`get_daily_weather(location, days=7, units="metric")` returns typed chronological local daily
records with validated units, offset-aware sunrise/sunset, provider-intended date labels,
provenance, correlation, and instructions.

## Tasks

- [ ] 2.1 Add the daily weather feature models (`DailyWeatherRequest`, `DailyForecast`,
  `DailyWeatherResponse`) and exports, using shared units/time/wind-direction/measurement
  components and existing field naming conventions; preserve nulls and avoid raw hourly arrays
  (R2, R3, R8, D4, D6). Verify: model/schema tests cover required fields, nulls, units, and
  re-exports.
- [ ] 2.2 Add daily retrieval to `WeatherService` using Open-Meteo `daily` variables,
  `forecast_days=days`, resolved timezone, `timeformat=unixtime`, and validated unit options;
  preserve provider-intended local date labels from request-time `utc_offset_seconds`, serialize
  sunrise/sunset with `zoneinfo`, keep nulls/short data, validate metadata, and add retrieved-at/
  provenance/request ID (R2, R3, R8, D1, D3, D6, D7). Verify: provider tests cover 1–16 days,
  units/auto, missing fields, date labels across offsets, short/malformed payloads, and errors.
- [ ] 2.3 Register `get_daily_weather` with `days: Annotated[int, Field(ge=1, le=16)] = 7` and
  `units: Literal["metric", "imperial", "auto"] = "metric"` in the server/service wiring and
  exports; keep four-tool catalog ready for alerts phase (R3, R8, D4, D7). Verify: eager/dynamic
  contract tests validate output schema, invalid horizons/enums, location errors, and request IDs.
- [ ] 2.4 Add `features/daily_weather/instructions.md` covering horizon limits, today's partial
  aggregate, longer-range uncertainty, most-severe daily code versus warning, precipitation
  probability-maximum meaning, fixed-offset daily aggregation limitation, units, provenance, and
  null handling (R9 part). Verify: doc scan/tests pass.

## Rollout

None beyond the plan's Rollout & rollback.
