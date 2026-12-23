---
phase: 2
title: Daily forecasts
status: impl-reviewed
branch: feat/7-daily-forecasts
base: 45386b0ae0f75f4f833788d7dc37275dda3724e9
delivers: [R2, R3]
design_review: { status: passed, rounds: 6, last: 2026-12-23 }
impl_review: { status: passed, rounds: 1, last: 2026-12-23 }
approved: 2026-12-23
---

# Phase 02 · Daily forecasts

## Goal

`get_daily_weather(location, days=7, units="metric")` returns typed chronological local daily
records with validated units, offset-aware sunrise/sunset, provider-intended date labels,
provenance, correlation, and instructions.

## Tasks

- [x] 2.1 Add `features/daily_weather/` models (`DailyWeatherRequest` inheriting shared
  `LocationRequest`, `DailyForecast`, `DailyWeatherResponse`) and exports using shared units/time/
  wind-direction/measurement components; pin `requested_days`, preserve nulls, avoid raw hourly
  arrays (R2, R3, D4, D6, D7). Verify: model/schema tests cover fields, nulls, units, exports, and
  shared invalid-location reuse.
- [x] 2.2 Add daily retrieval using the shared `_fetch_weather` fetch/validation helper from phase 1
  in `mcp_weather/weather_service.py` (one helper handles network mapping, malformed 200 JSON/body-read decode, unit metadata, sanitized correlation
  logs): Open-Meteo `daily` variables, `forecast_days=days`, resolved/injected UTC clock, resolved
  timezone (legacy "auto" from provider response; missing/unparseable -> malformed) and provider-intended `date` label from request-time offset, timeformat
  unixtime, request-time `utc_offset_seconds` for provider date labels, `zoneinfo` sunrise/sunset,
  nulls/short/malformed handling, metadata mismatch (`internal_error`), retrieved-at/provenance/
  request ID (R2, R3, D1, D3, D4, D6, D7). Verify: provider tests cover 1-16 days, units/auto,
  missing fields, date labels across offsets/DST, short/malformed daily core and malformed 200 JSON/body-read errors,
  mismatch, legacy timezone auto, and errors.
- [x] 2.3 Register `get_daily_weather` with exact signature `location: str, days: Annotated[int,
  Field(ge=1, le=16)] = 7, units: Literal["metric", "imperial", "auto"] = "metric"`, wire server/
  service/exports, and update exact tool-list/field-set/helper-signature assertions (`tests/test_contract.py`, `tests/test_server.py`, `tests/test_provider_errors.py`, `tests/test_weather_service.py`) from two to three tools while keeping eager default/ADR-0001 (R2, R3, D4,
  D7). Verify: eager contract tests validate schema/fields, invalid horizons/enums
  (`invalid_arguments`), location errors, request IDs, dynamic `call_tool` for daily, and exact
  three-tool eager catalog.
- [x] 2.4 Add `features/daily_weather/instructions.md` covering horizon limits, today's partial
  aggregate, longer-range uncertainty, most-severe daily code versus warning, precipitation
  probability-maximum meaning, fixed-offset daily aggregation limitation (why labels use request
  offset while sunrise/sunset use IANA), units, provenance, and null handling; add path to
  `tests/test_docs.py` `LAUNCH_DOCS` (R9 part). Verify: doc scan/tests pass.

## Rollout

None beyond the plan's Rollout & rollback; run AGENTS checks from a clean checkout before the first
implementation review.
