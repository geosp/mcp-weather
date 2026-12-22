---
phase: 2
title: Daily forecasts
status: draft
branch: null
base: null
delivers: [R2, R3]
design_review: { status: changes-requested, rounds: 2, last: 2026-12-22 }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 02 · Daily forecasts

## Goal

`get_daily_weather(location, days=7, units="metric")` returns typed chronological local daily
records with validated units, offset-aware sunrise/sunset, provider-intended date labels,
provenance, correlation, and instructions.

## Tasks

- [ ] 2.1 Add `features/daily_weather/` request/response models (`DailyWeatherRequest`,
  `DailyForecast`, `DailyWeatherResponse`) and exports using shared units/time/wind-direction/
  measurement components and existing naming conventions; preserve nulls and avoid raw hourly
  arrays (R2, R3, D4, D6). Verify: model/schema tests cover fields, nulls, units, and re-exports.
- [ ] 2.2 Add daily retrieval to `WeatherService` using Open-Meteo `daily` variables,
  `forecast_days` 1-16 accepted, resolved timezone, `timeformat=unixtime`, validated unit options,
  injected UTC clock, request-time `utc_offset_seconds` for provider date labels, `zoneinfo` for
  sunrise/sunset, null/short/malformed handling, metadata mismatch (`internal_error`),
  retrieved-at/provenance/request ID, and correlated sanitized logs (R2, R3, D1, D3, D4, D5, D6,
  D7). Verify: provider tests cover 1-16 days, units/auto, missing fields, date labels across
  offsets/DST fixtures, short/malformed payloads, metadata mismatch, and errors.
- [ ] 2.3 Register `get_daily_weather` with `days: Annotated[int, Field(ge=1, le=16)] = 7` and
  `units: Literal["metric", "imperial", "auto"] = "metric"`? Use exact signature `days: int = 7,
  units: Literal["metric","imperial","auto"] = "metric"` with `Annotated` bounds, wire server/
  service/exports, and keep catalog ready for alerts (R2, R3, D4, D7). Verify: eager contract tests
  validate output schema/fields, invalid horizons/enums (`invalid_arguments`), location errors,
  request IDs, and dynamic `call_tool` for daily; no listing assertion breaks ADR-0001.
- [ ] 2.4 Add `features/daily_weather/instructions.md` covering horizon limits, today's partial
  aggregate, longer-range uncertainty, most-severe daily code versus warning, precipitation
  probability-maximum meaning, fixed-offset daily aggregation limitation, units, provenance, and
  null handling; add path to `tests/test_docs.py` `LAUNCH_DOCS` (R9 part). Verify: doc scan/tests
  pass.

## Rollout

None beyond the plan's Rollout & rollback.
