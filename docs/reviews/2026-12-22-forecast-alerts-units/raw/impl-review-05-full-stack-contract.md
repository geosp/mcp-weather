# v0.5.0 full-stack contract review — R1–R10, D1–D9 (diff `3a64940..a33d2b5`)

Reviewed the complete stacked change `master...feat/7-docs-release`: merge base `3a64940`, head `a33d2b5`, covering PRs #8 → #9 → #10 → #11. The brief named `a33d2b5` as master, but that commit is the PR #11 head; master is `3a64940`. No Blockers and no Majors found.

## 1. Promise inventory

### R1 — rolling hourly horizon
`next_local_hour_boundary` (`mcp_weather/shared/time_utils.py`) follows the D1 formula: floor in local offset, +1h if the floor is in the past, then advance minute by minute until the local time is on the hour. `_fetch_weather` requests `forecast_hours=hours+2` with `timeformat=unixtime`. `_build_hourly_forecast` keeps epochs at or after the boundary and takes the first `hours`. Shorter value arrays give nulls, and malformed core data raises `MalformedProviderPayloadError`. Tests cover 10:30, 10:00, 23:30, US spring-forward/fall-back exact counts, IST conversion, short/empty time lists and malformed core. Mutations to `hours+2` and to the +1h step are caught.

### R2 — units
`shared/units.py` validates raw provider metadata per section: converted fields are required, `%`/`°`/UV are checked when present. It maps display units through `unit_profile`, and `resolve_unit_system` handles `auto`. Mismatches are covered by tests. The legacy country-name fallback is only partly covered (N1).

### R3 — daily
`format_fixed_offset_date` labels each day with the request-time `utc_offset_seconds`, and sunrise/sunset are converted with IANA rules. The 1–16 bound uses `StrictInt` (accepted as J1/L15). A DST fixture test exists, and the mutation to `zoneinfo` date labels is caught.

### R4 — current/hourly variables
The variable lists match notes D1. Missing `weather_code`, `weather`, direction and current `time` all come back null. An unknown WMO code returns `Unknown (<code>)`.

### R5–R7 — alerts status, ordering and NWS bounds
`WeatherAlertsService` validates the location, then geocodes with `use_cache=False`, then wraps both NWS requests in one `asyncio.timeout(15)`. Each request uses `ClientTimeout(10, connect=5)`, and bodies go through `read_provider_json` with a 2 MiB cap. `InvalidPoint` detection requires status 400/404, the `application/problem+json` media type with parameters ignored, the exact `type`, and a matching non-bool `status`. The sort key follows the R6 formula. Mutations caught: cache bypass, media type, status match, deadline, cap, Accept header, casefold id sort, and the unsupported-path timezone.

### R8 — timestamps, provenance, correlation, logs
Timestamps are RFC 3339 with an offset or `Z`. The `current_age_seconds` formula is tested. Correlation uses a ContextVar, the middleware and `correlation_log`. Removing the middleware is not observable (F2), and exception text in three tool handlers' logs is not checked (F3).

### R9 — instructions, docs, release
Server `instructions`, `service_description` and all four instruction files carry the alert guidance and status semantics, enforced by `tests/test_docs.py`. The version is 0.5.0, `uv.lock` passes `uvx --from uv==0.13.5 uv lock --check`, and the decision-log rows qualify both earlier provider rows and record the close-time ADR review. Tests check for stale `v0.4.0` references.

### R10 — offline verification, demo record, size comparison
The test suite runs offline behind an autouse guard. An AST test checks that every module binding `ClientSession` is guarded; there are five such bindings. I reproduced the fixture comparison: 9177 vs 3367 bytes, ratio 2.726.

## 2. Universal claims sweep

- **"Missing/invalid optional fields do not invalidate support" (R7) and "invalid IANA normalized to `auto`" (D3):** these fail for timezone names longer than 255 characters (F1).
- **"Zero NWS calls on validation/geocoding failure":** holds; tested at `tests/test_weather_alerts_service.py:861,872`.
- **"Never cache alerts" / "no geocoding cache read/write":** holds; tested, and the mutation is caught.
- **"All typed alert results carry `request_id`":** holds on every `_build_response` path.
- **"Logs never contain unfiltered exception text":** holds in the code today, but the tests enforce it only for the services and the alerts tool (F3).
- **"Up to two NWS requests":** holds per `_nws_json` call. A 301 redirect for 5-decimal coordinates could add a hop through aiohttp's automatic redirect handling. I did not confirm this against NWS (N6).
- **"Every `ClientSession` binding guarded":** holds; the AST test compares the set of bindings with `OUTBOUND_GUARD_TARGETS`.

## 3. Observability

Mutations run in a scratch clone and reverted after each run.

- **Caught:** `forecast_hours` +1, removed boundary +1h, `zoneinfo` daily date, alerts using the cache, exact media-type match, ignored status match, 30s deadline, 4 MiB cap, `application/json` Accept, id sort without casefold, null unsupported timezone, `{exc}` in the alerts/weather/geocoding service logs, `{exc}` in the alerts tool log.
- **Missed (357 passed):** `create_middleware()` returning `[]` (F2); `{exc}` in the hourly, daily and geocoding tool error logs (F3); the legacy US name set reduced to `{"united states"}` (N1).
- **Equivalent mutation, not a gap:** using `resolved_timezone` in the points-phase exception branch, because it equals `fallback_timezone` there.

## 4. Reuse and placement

The forecast and daily paths share the `_fetch_weather` helper. All three providers share the `read_provider_json` reader. Alerts reuse the shared `GeocodingService` instance, which is tested. `WeatherService` still builds its own `GeocodingService` over the same cache; this predates the change and is harmless.

## 5. Findings

### Minor

#### F1. Timezone names longer than 255 characters raise `OSError` past every typed or normalizing path

- **Location:** `mcp_weather/shared/time_utils.py:28`. Callers: `mcp_weather/weather_alerts_service.py:107,325`, `mcp_weather/shared/models.py:94`, `mcp_weather/geocoding_service.py:471`.
- **Requirement / decision:** R7 ("missing/invalid optional fields do not invalidate support"); D3 (`LocationInfo` normalizes invalid IANA names to `"auto"`); decision-log row 2026-12-22 (malformed cache records are validated and evicted).
- **Failure scenario:** `parse_zoneinfo` catches only `ZoneInfoNotFoundError` and `ValueError`, but `ZoneInfo("A"*300)` raises `OSError` (ENAMETOOLONG). Pydantic does not wrap `OSError` in a `ValidationError`, so the error escapes:
  1. If NWS `/points` returns such a `timeZone`, `get_weather_alerts` raises and the tool returns a kit `internal_error` instead of `success` with the location timezone.
  2. If Open-Meteo geocoding returns one, `LocationData` raises, giving `internal_error` instead of normalizing to `"auto"`.
  3. If a Redis cache entry holds one, `from_dict` raises `OSError`, which the `except (KeyError, TypeError, ValueError, ValidationError)` at `geocoding_service.py:471` does not catch. The entry is never evicted, and every lookup of that location fails until the TTL expires.
- **Evidence:** Probe with a fake session: `/points` 200 with `timeZone="A"*300` followed by an empty FeatureCollection → `RAISED OSError`. `LocationData(1, 2, "x", "y", "B"*300)` → `RAISED OSError`. A `timeZone` containing a NUL byte is handled correctly (`success`, location timezone).
- **How to expose:** Add an alerts-service test with an overlong `/points` `timeZone` expecting `success`, plus a `LocationInfo`/cache test expecting `"auto"` or eviction. Fix by catching `OSError` in `parse_zoneinfo`, or by rejecting names over 255 characters first.

#### F2. Correlation middleware installation is unobservable; the "dynamic inner reuses outer ID" tests pass vacuously

- **Location:** `mcp_weather/server.py:130`; `tests/test_contract.py:789,945,1081`
- **Requirement / decision:** D5 ("outer proxy/call_tool enters scope, inner tool reuses ID"); task 1.4 ("register correlation middleware via `WeatherMCPServer.create_middleware()` with outer scope/inner reuse/fallback").
- **Failure scenario:** Each tool handler opens its own `request_context()`. If `create_middleware()` stops returning `RequestCorrelationMiddleware`, every tool-module log record still shares the returned `request_id`, so the dynamic tests still pass. Logs emitted in the outer `call_tool` scope, including the middleware's own "MCP tool call started" record and any kit logs around dispatch, would lose correlation without any test failing.
- **Evidence:** Mutation `create_middleware()` → `return []` gives **357 passed**. No test references `RequestCorrelationMiddleware` or `create_middleware`. The dynamic tests capture INFO only and filter to the tool modules.
- **How to expose:** Assert that `WeatherMCPServer(...).create_middleware()` contains a `RequestCorrelationMiddleware`. In the dynamic test, capture DEBUG records from `mcp_weather.shared.correlation` and assert that the outer "MCP tool call started" record's `request_id` equals the ID the inner tool returns.

#### F3. Exception-text redaction in the hourly, daily and geocoding tool-handler error logs has no test

- **Location:** `mcp_weather/features/hourly_weather/tool.py:70`, `mcp_weather/features/daily_weather/tool.py:70`, `mcp_weather/features/geocoding/tool.py:74`; `tests/test_contract.py:672`
- **Requirement / decision:** R8 ("logs never contain … unfiltered exception text"); D5 (tests check `caplog.records` and extras for the sentinel exception text).
- **Failure scenario:** One of these handlers starts interpolating `{exc}` into its "MCP tool error in …" log. A provider or library exception message carrying upstream content then reaches the logs, and no test fails. `test_unexpected_exception_generic_message` checks only the kit error envelope. Only the alerts tool has a caplog sentinel test (phase 03 fix M7).
- **Evidence:** Mutations adding `{exc}` to each of the three log calls each give **357 passed**. The same mutation in `features/weather_alerts/tool.py:68` fails a test.
- **How to expose:** Extend `test_unexpected_exception_generic_message` (parametrized over all four tools) with `caplog`, and assert that `SECRET_RUNTIME` is absent from every record's `getMessage()` and every extra attribute.

### Nits (one line each)

- **N1** `mcp_weather/shared/units.py:151` / `tests/test_weather_service.py:545` — the D3 legacy US names "United States of America" and "USA" are untested; reducing the set to `{"united states"}` passes all 357 tests.
- **N2** `docs/plans/2026-12-22-forecast-alerts-units/plan.md:5`, `phases/04-docs-release.md:9`, `reviews.md:352,380`, `notes.md:260` — records are dated 2026-12-24, but every commit through `a33d2b5` is dated 2026-12-23 -0500. `notes.md` says "2026-12-24 close", while the decision log and `adr_review` say 2026-12-23.
- **N3** `docs/plans/2026-12-22-forecast-alerts-units/phases/03-alerts.md:46` — stray text "and x and `mcp_weather.features.weather_alerts.tool`" in the task 3.2 verify list.
- **N4** `tests/test_weather_alerts_service.py:814` — the cumulative-deadline case uses real sleeps (0.05 + 0.05 against 0.08). If a loaded CI runner stretches the first sleep past 0.08, `supported` becomes `None` and the test fails. Wider margins or a fake clock would avoid this.
- **N5** `docs/demos/2026-12-22-forecast-alerts-units/README.md` commands hard-code machine paths (`/tmp/kilo/...`, `/home/geo/develop/...`); the commands reproduce only after changing the paths. Use `$REPO`/`$TMP` placeholders.
- **N6** "Up to two NWS requests" (`README.md:62-63`, alert instructions) counts calls, not HTTP hops. If NWS redirects 5-decimal `/points` coordinates, aiohttp follows the redirect within the same deadline. Not verified live.

## 6. Verification and merge readiness

Commands run from a fresh clone of `feat/7-docs-release` at `a33d2b5`:

| Check | Result |
| --- | --- |
| `uv sync --locked` | ok |
| `uv run ruff check .` / `uv run ruff format --check .` | All checks passed / 49 files already formatted |
| `uv run mypy` | Success: no issues found in 27 source files |
| `uv run pytest` | 357 passed, 157 warnings (key-value store stability warnings only) |
| `uv run .agents/sync_agents.py --check` | ok, 0 generated agent files out of date |
| `uvx --from uv==0.13.5 uv lock --check` | Resolved 108 packages, no changes |
| `plan-tool.py check docs/plans/2026-12-22-forecast-alerts-units` | 0 errors, 0 warnings |
| `fixture_check.py --legacy-python <v0.4.0 clone>/.venv/bin/python` | rc=0; v0.5.0 9177 bytes, v0.4.0 3367 bytes, ratio 2.726 (≤4x); 2 fixture requests per version; multi → success (2 alerts, Extreme/Immediate first); empty → success; unsupported → unsupported; unavailable → unavailable; oversize → unavailable |
| `git status` in the clone after the runs | clean |

**Not verified:** live Open-Meteo and NWS observations (no external calls made); the NWS redirect hop count (N6); CI beyond the `gh pr view` rollups, where `ci-ok` and all listed checks are SUCCESS for #8–#11.

**Merge readiness:**
- **PR state:** #8 → `master`, #9 → #8, #10 → #9, #11 → #10. All four are open, not drafts, `MERGEABLE` and green. `Closes #7` appears only in #11; #8–#10 say `Part of #7`.
- **Merge order:** GitHub currently links no closing issue to #11 because its base is not the default branch. Merge bottom-up: #8 into `master` first, then retarget and merge #9, #10 and #11 into `master` in turn. If #11 lands on a stacked branch instead, close #7 by hand. Use merge commits or sequential rebases, because squash-merging #8 would make #9–#11 conflict.
- **Owner-only:** the `v0.5.0` tag and Docker publish happen after the merge. `compose.yaml` and the READMEs already reference `v0.5.0`, which does not exist until the tag is created.
- **Remaining risk:** low. F1 needs an unrealistic provider or cache value to trigger. F2 and F3 are test gaps, not current defects.
