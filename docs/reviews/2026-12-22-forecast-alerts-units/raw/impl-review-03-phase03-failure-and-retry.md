# Failure-Lens Review — Phase 03 (authoritative NWS weather alerts)

**Diff reviewed:** `16e75d2..b3d9b20`  
**Scope:** `mcp_weather/weather_alerts_service.py`, `features/weather_alerts/*`, `config.py`, `server.py`, `models.py`, tests/docs diff.

## Long-running units and failure trace

There is no batch loop, background job, script, or consumer in this diff. The only long-running units are the tool handler and alert service call. Server initialization/registration is synchronous and holds no persisted state.

### 1. `get_weather_alerts` tool (`mcp_weather/features/weather_alerts/tool.py:35-71`)

1. `WeatherAlertsRequest(location=location)` — synchronous validation (`tool.py:37`). Failure logs validation error and raises `ToolError("Invalid location")` (`tool.py:38-45`). No session, no network, no correlation scope entered.
2. `with request_context():` — ContextVar set and reset in `finally` (`correlation.py:31-39`).
3. Log "MCP tool called" (`tool.py:49-53`).
4. `async with ClientSession() as session:` — session enter/exit (`tool.py:54`).
5. `await alerts_service.get_weather_alerts(session, request.location)` (`tool.py:55`) — trace below.
6. Log "MCP tool completed" (`tool.py:56-60`).
7. Return response (`tool.py:61`); `ToolError` re-raised (`62-63`); other `Exception` logged by `error_type` and re-raised (`64-71`). Cancellation is `BaseException` and is not caught.

### 2. `WeatherAlertsService.get_weather_alerts` (`mcp_weather/weather_alerts_service.py:279-421`)

1. Validate request model (`285-287`); no state.
2. `with request_context() as request_id:` (`289`) — reuses outer tool/middleware ID if present (`correlation.py:34`), resets on exit.
3. Log "Fetching NWS alerts" (`290`).
4. `await geocoding_service.get_location_coordinates(session, location, use_cache=False)` (`291-293`):
   - Enters nested `request_context()` reusing the same ID (`geocoding_service.py:463`).
   - With `use_cache=False`, skips both `cache.get` and `cache.put` (`geocoding_service.py:466-467`, `488-489`). Nothing under the geocoding key is read, written, deleted, or partially updated.
   - `await geocode_location` (`geocoding_service.py:486`): logs (`233`), `await session.get(...)` context (`236`, 30s/10s timeout at `126`), `await read_provider_json(resp)` (`246`).
   - `read_provider_json` (`http_utils.py:31-53`) awaits `_read_bounded` (`43`), which loops `await content.read(65536)` and raises `MalformedProviderPayloadError` once total exceeds 2 MiB (`http_utils.py:16-28`), then decodes JSON (`44-47`). Network errors propagate; malformed JSON/shape raises `MalformedProviderPayloadError`.
   - Constructs `LocationData` (`411-418`), log (`420-425`), returns.
   - `geocode_location` maps `ClientError`/`TimeoutError` to `ToolError("Geocoding service unavailable")` (`433-440`), re-raises `MalformedProviderPayloadError` (`431-432`), logs unexpected exceptions without message (`441-448`).
5. Compute fallback timezone from location IANA (`294-298`; `parse_zoneinfo` at `time_utils.py:22-29`), initialize `office`/`forecast_zone`/`county`/`phase`/`resolved_timezone` per call (`299-306`).
6. `try: async with asyncio.timeout(15.0):` (`308-309`), one deadline covering both NWS calls.
7. `await self._nws_json(session, points_url)` (`310-312`):
   - `async with session.get(..., headers=..., timeout=ClientTimeout(total=10, connect=5))` (`235-240`).
   - `await read_provider_json(response)` only for 200/400/404 (`244-245`), bounded at 2 MiB.
8. If points 200: validate Feature/properties (`92-98`), extract metadata/timezone (`315-320`), build coverage (`321-326`), set `phase = "alerts"` (`327`), then `await self._nws_json(alerts_url, params={"point": "lat,lon"})` (`328-334`).
9. Outcomes are returned from `_build_response` (`248-277`), which builds the Pydantic response, sets `retrieved_at` from injected UTC clock (`267`; `format_utc` at `time_utils.py:41-43`), logs status (`272-276`), and returns.
10. `except (ClientError, TimeoutError, MalformedProviderPayloadError)` (`399-421`) maps NWS-section failures by `phase`: `supported=None` if failure before points 200, `supported=True` plus points metadata if after; timezone falls back correctly (`413`).
11. Exit `request_context` and tool scope; session closes.

## Failure-state analysis

- **Failure before any state is saved:** no persistent state exists in this path. The only persistent dependency is the geocoding cache, and `use_cache=False` guarantees no read/write (`geocoding_service.py:466,488`). Retry or next fresh run re-geocodes (`291-293`) and re-issues both NWS requests.
- **Death after the last save but before completion:** there is no save. No alert cache exists (R5/D2; test asserts store unchanged at `tests/test_weather_alerts_service.py:745-771`). The next run starts fresh with a new geocode and fresh NWS calls.
- **Partially applied write:** none. `_read_bounded` discards partial chunks when raising (`http_utils.py:16-28`); response/session contexts close on error; no cache write occurs.
- **State a previous run left under the same key or id:** the geocoding key may hold a prior forecast-call entry, but the alert path neither reads nor overwrites it (`geocoding_service.py:466,488`). Request IDs come from `uuid4()` per call (`correlation.py:21-23,34`), not reused. Duplicate provider alert IDs are retained and tie-broken by original provider index (`weather_alerts_service.py:141-150,201`).
- **Cancellation:** external `CancelledError` is a `BaseException`, so it bypasses the service's `except (ClientError, TimeoutError, MalformedProviderPayloadError)` (`399`) and the tool's `except Exception` (`64`). `request_context` resets in `finally` (`correlation.py:36-39`); `async with` blocks close responses and sessions. Only the internal timeout expiry is converted to `TimeoutError` and returned as typed `unavailable`, which matches R7. No cleanup callbacks or background work remain.
- **Two runs overlapping:** service state is read-only config/clock/geocoding reference (`214-218`); per-call variables are local (`294-303`); `request_context` is task-local (`correlation.py:16,35`); the tool creates a new `ClientSession` per call (`tool.py:54`); the shared geocoding cache is untouched. No shared mutable per-call state exists.
- **Helper behavior relied on:** `request_context` sets/resets a ContextVar (task-local) at `correlation.py:16,31-39`; `read_provider_json` propagates network exceptions from body reads and raises `MalformedProviderPayloadError` on decode/shape/oversize (`http_utils.py:41-47`); `get_location_coordinates` skips cache read and write when `use_cache=False` (`geocoding_service.py:466,488`).

No Blocker or Major findings.

## Findings

### Minor — Cumulative 15s deadline and its configured value are not verified

- **Location:** `tests/test_weather_alerts_service.py:723-742`; implementation `mcp_weather/weather_alerts_service.py:41,308-309`.
- **Requirement:** R7 / D2: "one overall 15s deadline" between the two NWS endpoints (`plan.md:179,217`).
- **Failure scenario:** A future change moves `asyncio.timeout(...)` inside `_nws_json` or gives each endpoint its own 15s deadline. With points taking 9s and alerts taking 9s, a real call would take ~18s, violating the single overall deadline, yet the current tests would still pass because each delayed case stalls only one request. Separately, the deadline is read from a module constant that the test monkeypatches (`tests/test_weather_alerts_service.py:724`), so changing the default from `15.0` to e.g. `30.0` would not fail any test; only the documentation-string assertions check "15s".
- **Evidence:** `weather_alerts_service.py:309` wraps both awaits in one `asyncio.timeout`, which is correct today; the existing tests at `723-742` test only one slow response at a time and never assert the default constant. The 10s/5s per-request values are asserted at `687-690`.
- **How to expose:** Add a test with `NWS_OVERALL_DEADLINE_SECONDS` patched to `0.05`, points delay `0.03`, and alerts delay `0.03` (sum > deadline, each below it), asserting `status == "unavailable"` with `coverage.supported is True`; also assert the unpachted `NWS_OVERALL_DEADLINE_SECONDS == 15.0`.

### Minor — Malformed geocoding payload propagation through the real alerts service is untested

- **Location:** `mcp_weather/weather_alerts_service.py:291-293,308,399-421`; `tests/test_weather_alerts_service.py:866-871`; `tests/test_contract.py:813-827`.
- **Requirement:** D7 / notes D7: malformed geocoding data and unexpected exceptions remain `internal_error`, while geocoding `ClientError`/`TimeoutError` keep `tool_error` (`plan.md:237`; `notes.md:210-214`).
- **Failure scenario:** A regression that moves the geocoding await inside the NWS `try` block (or broadens the catch) would turn a malformed geocoding 200 body into a typed `unavailable` alert result instead of `internal_error`. Existing tests would not catch this: `test_unexpected_geocoding_error_propagates` uses `RuntimeError` (not `MalformedProviderPayloadError`), and `test_malformed_provider_maps_to_internal_error` in `test_contract.py` replaces `alerts_service.get_weather_alerts` entirely (`build_app` at `tests/test_contract.py:257`), bypassing the real service.
- **Evidence:** In the current code the geocoding call is outside the NWS `try` (`291-293` vs `308`), and `MalformedProviderPayloadError` is re-raised by `geocoding_service.py:431-432`, so current behavior is correct.
- **How to expose:** In `tests/test_weather_alerts_service.py`, make `fake_geocode` raise `MalformedProviderPayloadError("malformed")` and assert `service.get_weather_alerts(...)` raises it (or through the MCP test app assert `error.code == "internal_error"` and no NWS calls were made).

## Nits

- `mcp_weather/weather_alerts_service.py:133` — `_classification_key` strips whitespace before `casefold()`, so `" Severe "` ranks as known Severe and `" "` ranks as Unknown instead of following R6's literal `casefold` formula; harmless for real NWS values, but a literal deviation from the stated sort key.
- `mcp_weather/weather_alerts_service.py:154-155` — `_map_alert` validates `feature.id` even when a valid `properties.id` is present, so a non-string unused `feature.id` makes an otherwise valid alert `unavailable`; provider IDs are strings, so low risk.
- `tests/test_weather_alerts_service.py` — no cancellation or genuinely overlapping-call test; current code is safe (`ContextVar` reset in `finally`, per-call session, no shared mutable state), but a concurrent two-call check would guard against future shared-state regressions.
