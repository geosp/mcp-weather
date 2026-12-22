---
phase: 3
title: Authoritative NWS weather alerts
status: draft
branch: null
base: null
delivers: [R5, R6, R7, R8]
design_review: { status: changes-requested, rounds: 2, last: 2026-12-22 }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 03 · Authoritative NWS weather alerts

## Goal

`get_weather_alerts(location)` queries NWS point coverage and active alerts through a separate
typed provider, returning explicit availability states, authoritative ordered records, correlated
logs/results, and agent instructions that never infer an all-clear from forecasts.

## Tasks

- [ ] 3.1 Add NWS config (`nws_alerts_url`, `nws_points_url`, `nws_user_agent` with
  `WEATHER_NWS_*` env support; default User-Agent `mcp-weather/0.5.0
  (https://github.com/geosp/mcp-weather)`) and alert feature models (`WeatherAlertsResponse`,
  `WeatherAlert`, `AlertCoverage`, status/input models) mapping exact NWS keys per notes D4;
  `coverage.supported: bool | None` is true on success, false unsupported, null when coverage is
  unverifiable; preserve provider strings/times/unknown classifications and nulls (R5, R6, R7,
  D2, D4, D8). Verify: config env/default tests and alert model/schema tests.
- [ ] 3.2 Implement separate `WeatherAlertsService` reusing geocoding and injected UTC clock:
  verify NWS `/points/{latitude},{longitude}` coverage/metadata, call
  `/alerts/active?point=latitude,longitude` with configured `User-Agent`, `Accept:
  application/geo+json`, total/connect timeouts 15s/5s, classify unsupported (400/404 invalid
  point) vs unavailable (transport/5xx/other/timeout/malformed), never cache alerts, map and
  preserve all alert fields without truncation, sort deterministically by severity rank, urgency
  rank, then `id`/provider index retaining unknowns and future onsets, add retrieved-at/coverage/
  provenance/request ID, and use correlated sanitized logs (R5, R6, R7, R8, D2, D5, D8). Verify:
  fake-session tests cover polygon/non-polygon alerts, future-onset watch with distinct
  `ends`/`expires`, empty success, unknown classifications, timeout/HTTP/malformed/unsupported
  cases, headers/timeouts, tie-break ordering, `caplog` sentinel redaction/correlation, and two
  calls produce different request IDs; extend `tests/conftest.py` and
  `tests/test_outbound_guard.py` with alert module bindings and self-test.
- [ ] 3.3 Register `get_weather_alerts` tool and service wiring with the shared geocoding service;
  preserve location/geocoding `tool_error` behavior, keep alert outages isolated from forecast
  tools, and expose typed status/null alerts with `request_id` and correlated middleware logs
  (R5, R7, R8, D2, D5, D7). Verify: eager contract test lists exactly four tools, dynamic test
  searches/calls all four through `call_tool` (not `list_tools` direct tools), validates alert
  output schema/status states, checks invalid-location and both geocoding-error `tool_error`
  cases on alerts, checks request IDs, and checks an alert `unavailable` result while
  `get_hourly_weather` still succeeds.
- [ ] 3.4 Add `features/weather_alerts/instructions.md` (and add to `tests/test_docs.py`
  `LAUNCH_DOCS`), and update hourly/daily instructions and server `instructions` so agents consult
  `get_weather_alerts` for warnings, severe-weather/safety questions, and briefings making alert
  claims; document status/coverage scope (active NWS alerts only, not every official product),
  issuing-authority guidance, and no safety/inferred all-clear claims (R9 part). Verify: doc/
  instruction scan tests pass and server dynamic instructions remain concise.

## Rollout

None beyond the plan's Rollout & rollback.
