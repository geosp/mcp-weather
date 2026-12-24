---
phase: 3
title: Authoritative NWS weather alerts
status: done
branch: feat/7-weather-alerts
base: 16e75d257153ed2c75037054027a4ff2e50cb248
delivers: [R5, R6, R7, R8]
design_review: { status: passed, rounds: 6, last: 2026-12-23 }
impl_review: { status: passed, rounds: 2, last: 2026-12-23 }
approved: 2026-12-23
---

# Phase 03 · Authoritative NWS weather alerts

## Goal

`get_weather_alerts(location)` queries NWS point coverage and active alerts through a separate
typed provider, returning explicit availability states, authoritative ordered records, bounded
payloads, correlated logs/results, and instructions that never infer an all-clear from forecasts.

## Tasks

- [x] 3.1 Add NWS config (`nws_alerts_url`/`WEATHER_NWS_ALERTS_URL` default
  `https://api.weather.gov/alerts/active`, `nws_points_url`/`WEATHER_NWS_POINTS_URL` default
  `https://api.weather.gov/points`, `nws_user_agent`/`WEATHER_NWS_USER_AGENT` default derived from
  package version `mcp-weather/{version} (https://github.com/geosp/mcp-weather)`) and alert models
  (`WeatherAlertsResponse`, `WeatherAlert`, `AlertCoverage`, `WeatherAlertsRequest` inheriting shared
  `LocationRequest`) with fixed `provider`/`scope` values, coverage `office`<-`cwa`,
  `forecast_zone`<-`forecastZone`, `county`<-`county`, `supported: bool | None` (true when `/points` confirmed support
  even if alerts fail, false valid invalid-point, null unverified), nullable response `timezone`,
  alert `id`<-`properties.id` else `feature.id`, `source_url`<-`web`, `source_id`<-`@id` else feature
  id (both preserved), exact NWS keys (`instruction`, `area_desc`, `message_type`,
  `sender_name`), preserving provider strings/times/unknown/nulls (R5-R8, D2, D4, D8). Verify: config env/default tests and alert model/schema tests.
- [x] 3.2 Implement separate `WeatherAlertsService` in `mcp_weather/weather_alerts_service.py` reusing geocoding with cache bypass (no geocoding cache read/write) and injected UTC clock: validate/geocode first (failures keep `tool_error` before NWS calls), then use one shared NWS request helper: both `/points/{latitude},{longitude}` and
  `/alerts/active?point=latitude,longitude` receive `User-Agent`, `Accept: application/geo+json`,
  per-request total/connect timeouts 10s/5s, one overall 15s deadline, and a 2 MiB response cap
  (oversized/malformed/transport/5xx/timeout/cap -> typed `unavailable`, `alerts: null`); only
  valid `InvalidPoint` Problem Details (HTTP 400/404, `Content-Type` media type `application/problem+json` ignoring parameters, exact `type`, matching `status`) -> `unsupported`; `/alerts/active` 200 must be object with `features` list, each feature object with object `properties`; empty/missing/non-list/feature/properties malformed -> `unavailable` (never false empty success); never cache alerts and bypass geocoding cache (tests assert repeated geocoding/NWS provider calls and unchanged cache); map/preserve fields once without
  raw geometry/duplicates; sort deterministically by severity/urgency ranks then `id`/provider
  index (known values matched case-insensitively; missing/null/empty/"unknown" variants rank Unknown; other strings after known casefold; output originals); future
  onsets retained; legacy timezone "auto" uses `/points` `timeZone`; add retrieved_at/coverage/request ID, correlated sanitized logs (caplog records/extra), all typed alert results carry request_id (error envelopes omit); two-call different IDs; record ADR-0002 departure/qualification in `docs/decision-log.md`
  during implementation, qualifying both earlier provider rows (R5-R8, D2, D5, D7, D8). Verify: fake-session tests cover polygon/non-polygon, future-onset distinct
  ends/expires, empty success, unknown/missing classifications, both endpoints headers/timeouts/cap,
  overall deadline, valid InvalidPoint vs gateway/malformed 400/404, oversized response, multi-alert
  long payload, unsupported/unavailable with nullable timezone, malformed FeatureCollection, sorting ties, no-cache call
  count/cache unchanged, log sentinel/extra checks, request IDs, safe sentinel-exception logging, and guard coverage for `mcp_weather.weather_alerts_service` and `mcp_weather.features.weather_alerts.tool`.
- [x] 3.3 Register `get_weather_alerts` tool/service with shared geocoding service; preserve
  location/geocoding `tool_error` behavior, isolate alert outages from forecasts, expose typed
  status/null alerts with `request_id` on all typed alert results including unavailable/unsupported and error envelopes unchanged;
  update exact tool-list assertions (`tests/test_contract.py`, `tests/test_server.py`) to four
  tools (R5-R8, D2, D5, D7). Verify: eager test lists exactly four; dynamic exposes `get_instructions`, searches/calls all four via `call_tool`; schema/status tests; invalid-location and both geocoding-error `tool_error`
  cases on alerts; alert `unavailable` while hourly still succeeds; request IDs; error envelope no
  `request_id`.
- [x] 3.4 Add `features/weather_alerts/instructions.md` and add only that new path to `tests/test_docs.py`
  `LAUNCH_DOCS` (daily path already added in phase 2); update hourly/daily instructions, server
  `instructions`, and `WeatherMCPServer.service_description` (dynamic bootstrap)
  so agents consult `get_weather_alerts` for warnings/severe-weather/safety/briefings making alert
  claims; document status/coverage scope, issuing-authority guidance, no-all-clear claims, and
  null/partial behavior (R9 part). Extend `tests/test_docs.py` with pytest content/stale assertions requiring the alert guidance, status semantics, no-all-clear rule, geocoding `request_id` wording, and module READMEs/compose refs.
  Verify: doc content/stale tests pass; `service_description` and server dynamic instructions reflect four-tool guidance and remain concise.

## Rollout

None beyond the plan's Rollout & rollback; document NWS egress/two-request load and run AGENTS checks
from clean checkout before first implementation review.
