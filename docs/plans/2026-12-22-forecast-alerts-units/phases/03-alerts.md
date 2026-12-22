---
phase: 3
title: Authoritative NWS weather alerts
status: draft
branch: null
base: null
delivers: [R5, R6, R7, R8, R9]
design_review: { status: none, rounds: 0, last: null }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 03 · Authoritative NWS weather alerts

## Goal

`get_weather_alerts(location)` queries NWS point coverage and active alerts through a separate
typed provider, returning explicit success/unavailable/unsupported states, authoritative alert
records in deterministic order, correlated logs/results, and agent instructions that never infer
an all-clear from forecasts.

## Tasks

- [ ] 3.1 Add NWS config (`nws_alerts_url`, `nws_points_url`, `nws_user_agent` with
  `WEATHER_NWS_*` env support) and alert feature models (`WeatherAlertsResponse`, `WeatherAlert`,
  `AlertCoverage`, status/input models) preserving provider strings/times/unknown classifications
  and nulls (R5, R6, R7, R8, D2, D4, D8). Verify: config env/default tests and alert model/schema
  tests.
- [ ] 3.2 Implement a separate `WeatherAlertsService` reusing geocoding: verify NWS
  `/points/{lat},{lon}` coverage and optional office/zone/county metadata, call
  `/alerts/active?point=LAT,LON` with configured `User-Agent`/`Accept: application/geo+json` and
  bounded timeout, classify unsupported/unavailable/success, never cache alerts, preserve all
  alert fields, sort deterministically by severity/urgency retaining every alert, and add
  retrieved-at/coverage/provenance/request ID with correlated logs and no raw upstream text
  (R5, R6, R7, R8, D2, D8). Verify: fake-session provider tests cover polygon/non-polygon alerts,
  future-onset watch with distinct `ends`/`expires`, empty success, unknown classifications,
  timeout/HTTP/malformed/unsupported cases, headers/timeouts, and ordering.
- [ ] 3.3 Register `get_weather_alerts` tool and service wiring with the shared geocoding service;
  preserve location/geocoding `tool_error` behavior, ensure alert outages do not affect forecast
  tools, and expose typed status/null alerts (R5, R7, R8, D2, D7). Verify: eager/dynamic contract
  tests list four tools, validate alert output schema and status states, and assert correlation ID.
- [ ] 3.4 Add `features/weather_alerts/instructions.md` and update hourly/daily instructions and
  server `instructions` so agents consult `get_weather_alerts` for warnings, severe-weather/safety
  questions, and briefings making alert claims; document status semantics, coverage scope
  (not exhaustive of every official product), issuing-authority guidance, and no safety/inferred
  all-clear claims (R9 part). Verify: doc/instruction scan tests pass.

## Rollout

None beyond the plan's Rollout & rollback.
