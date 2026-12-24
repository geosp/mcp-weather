# Failure review — phase 02 (daily forecasts)

Diff reviewed: `45386b0..5bac700`. Delivered requirements: R2, R3. Applicable Decisions: D1 (daily core/date part), D3, D4, D5, D6, D7. Phase tasks: 2.1–2.4.

Checks run: `uv run pytest -q` → 233 passed (warnings only, from `key_value` stability warnings), plus direct reproductions for the findings below.

**Verdict:** No Blocker or Major findings. Two Minor findings and several Nits.

---

## 1. Long-running units and ordered awaits/side effects

The diff introduces **no workflow, activity, batch loop, script, consumer, queue, or background job**. Everything runs request-scoped inside one MCP tool call. There is also no pause/wait primitive in this diff.

### A. MCP tool handler `get_daily_weather` — `mcp_weather/features/daily_weather/tool.py:32-73`

1. Sync construct `DailyWeatherRequest(location, days, units)` (`tool.py:38`). No await, no persistence. Validation failure logs and raises `ToolError("Invalid location")` (`tool.py:39-46`).
2. Enter `request_context()` (`tool.py:48`). Side effect: `ContextVar` set; reset in `finally` (`shared/correlation.py:32-39`).
3. Log call (`tool.py:50-54`). Side effect: log record with active request ID.
4. **Await** `weather_service.get_daily_weather(...)` (`tool.py:55-57`).
5. Log completion and return (`tool.py:58-63`).
6. Error paths: `ToolError` re-raised (`64-65`); `Exception` logged and re-raised (`66-73`). `CancelledError` is a `BaseException` (verified: not an `Exception` subclass), so it bypasses `except Exception` and `request_context` still resets.

### B. `WeatherService.get_daily_weather` — `mcp_weather/weather_service.py:597-665`

1. Sync validate location and days (`603-604`) before any context/network/persistence. `ValueError` on failure.
2. Enter `request_context()` (`605`) → `request_id` contextual side effect only.
3. Log fetch (`606`).
4. Enter `async with ClientSession()` (`608`); exit closes the session (`aiohttp/client.py:1392-1398`; `ClientSession.__aexit__` calls `close()`).
5. **Await** `geocoding_service.get_location_coordinates(session, location)` (`609-611`), detailed in C.
6. Sync `resolve_unit_system(units, country_code, country)` (`612-614`). May raise `ValueError` for invalid `units` — **after** step 5.
7. Sync compute `tz_for_request` by parsing cached location timezone; invalid/`"auto"` becomes `"auto"` (`615-619`).
8. **Await** `_fetch_weather(..., days=days)` (`620-627`), detailed in D.
9. Exit `ClientSession`.
10. `retrieved_at = ensure_utc(self._clock())` (`629`).
11. Sync validate `daily` object (`630-632`), response timezone (`634-637`), provider unit metadata (`639`), `utc_offset_seconds` (`640`), build daily records (`641-643`), build response (`645-658`), log success (`660-664`), return.
12. Exit `request_context()` resetting the ContextVar.

### C. Reused geocoding helper — `mcp_weather/geocoding_service.py:450-491`

1. Enter nested `request_context()` (`463`); reuses active ID, resets on exit (`shared/correlation.py:34-39`).
2. Compute cache key `location.lower().replace(" ", "")` (`464`).
3. **Await** `cache.get(cache_key)` (`467`). Read-side effect only.
4. If present, sync `LocationData.from_dict(cached)` (`470`):
   - `LocationData.from_dict` / `LocationInfo` validate and normalize `country_code` and timezone (`location_data.py:57-75`; `shared/models.py:76-106`).
   - Malformed entry: log warning and **await** `cache.delete(cache_key)` (`472-478`), then fall through to geocode.
   - Valid entry: log and return (`480-483`).
5. On miss: log, then **await** `geocode_location(session, location)` (`485-486`; implementation `199-448`):
   - sync parse/filter logging;
   - **await** `session.get(self.geocoding_url, ...)` context entry (`236`), response context exit releases/closes (`aiohttp/client_reqrep.py:1304`);
   - status check, then **await** `read_provider_json(resp)` (`246`);
   - build `LocationData`; no persistence. Provider/transport errors map to `ToolError` / `MalformedProviderPayloadError` (`429-448`).
6. **Await** `cache.put(cache_key, location_data.to_dict())` (`489`). `to_dict()` (`location_data.py:45-55`) is fully constructed before the call.
7. Return `location_data` (`491`).

Store/wrapper behavior verified in installed source:
- Memory: `BaseStore.put` builds `ManagedEntry`, then `MemoryStore._put_managed_entry` calls `MemoryCollection.put` which serializes (`dump_json`) before assigning the dict entry (`key_value/aio/_utils/serialization.py:151-176`; `key_value/aio/stores/memory/store.py:78-80`, `160-174`). No await between serialization and assignment, so no partial entry from cancellation in one process.
- Redis: `RedisStore._put_managed_entry` writes via one `SET`/`SETEX` (`key_value/aio/stores/redis/store.py:347-364`), atomic at the server. Reads swallow corrupt JSON as miss (`320-323`). Redis wrapper chain is `TTLClampWrapper(FallbackWrapper(TimeoutWrapper(RedisStore), UnavailableCacheStore, write_to_fallback=True), ...)` (`mcp_service_kit/cache.py:105-113`). `TimeoutWrapper` uses `asyncio.wait_for` (`key_value/aio/wrappers/timeout/wrapper.py:36-74`); `FallbackWrapper` catches only `(Exception,)` on reads/writes/deletes (`key_value/aio/wrappers/fallback/wrapper.py:26,46-50,74-79`), delegating fallback writes to `UnavailableCacheStore`/`NullStore` which drops them (`null/store.py:11-26`).

### D. Reused weather fetch — `mcp_weather/weather_service.py:291-361`

1. Sync horizon check (`302-303`), validate hours/days, build params (`304-322`). No state.
2. Inside `try`: **await** `session.get(self.weather_url, params=..., timeout=self.timeout)` context (`325`); timeout is cumulative for request/redirect/response/body consumption in aiohttp (`aiohttp/client.py:574-576`).
3. Status check; non-200 raises `ToolError` without reading body (`326-333`).
4. **Await** `read_provider_json(resp)` (`335`), which loops **await** `content.read(64 KiB)` until EOF and enforces the 2 MiB cap (`shared/http_utils.py:16-28`, `31-53`); JSON decode happens outside network-exception mapping (`http_utils.py:43-47`).
5. Log and return dict (`336-341`). Error mapping: `ToolError`/`MalformedProviderPayloadError` re-raised, `(ClientError, TimeoutError)` → fixed `ToolError`, other `Exception` logged/re-raised (`342-361`). `CancelledError` is not caught.
6. No persistence.

---

## 2. Failure-state checkpoints

| Checkpoint | Persisted state / what retry, resume, or fresh run reads |
| --- | --- |
| **Failure before any state is first saved** (tool validation, service location/days validation, cache.get failure, geocoding failure before `cache.put`) | Nothing written by daily. Cache is unchanged (unless a malformed cached entry was deleted at `geocoding_service.py:478`, after which the next run re-reads a miss and re-geocodes). Retry starts fresh; process death loses only in-memory `MemoryStore` entries. |
| **Death after last save before completion** (`cache.put` at `geocoding_service.py:489`, then weather fetch/response build dies) | Complete `LocationData` entry is saved when the store is Redis (TTL applied by `TTLClampWrapper`, `ttl_clamp/wrapper.py:43-53`); for in-process Memory store, process death discards it. Retry/fresh run reads cache hit (Redis) and refetches weather fresh; no partial response is emitted because the handler returns only after building the full `DailyWeatherResponse`. |
| **A write that partly applied** | `to_dict()` completes before `put`; MemoryStore serializes and assigns synchronously without an intermediate await (`memory/store.py:78-80`); Redis uses one atomic `SET`/`SETEX` (`redis/store.py:356-364`). Redis timeout fallback writes to a no-op store (`fallback/wrapper.py:74-79`; `cache.py:106-113`), so the caller may see success with no cached entry, but never a partial/corrupt value. `request_context` reset is in `finally` (`correlation.py:36-39`). |
| **State a previous run left under the same key or id** | Cache key is the normalized location string (`geocoding_service.py:464`). Legacy entries lacking `country_code`/`timezone` remain valid; malformed entries raise `ValidationError`/`KeyError`/`TypeError`/`ValueError` and are deleted and re-geocoded (`466-478`; covered by `test_cache.py:112-129,185-204`; `test_provider_errors.py:217-298`). Invalid IANA timezone normalizes to `"auto"` (`shared/models.py:92-95`; `test_cache.py:148-157`), so daily requests `timezone=auto` and validates the response timezone (`weather_service.py:615-619,634-637`). Legacy US country name resolves `auto` to imperial (`units.py:164-178`). Request IDs are per-call ContextVars only, never persisted; a fresh run always generates a new ID, and an exception/cancel resets the old one. |
| **Cancellation while waiting** | No pause/wait primitive exists. At every await, `CancelledError` propagates: `FallbackWrapper` catches only `Exception` (`fallback/wrapper.py:26,46-50`), `TimeoutWrapper`/`wait_for` propagates outer cancellation, tool/service `except Exception` does not catch it, `ClientSession`/response context managers close (`aiohttp/client.py:1392-1398`; `client_reqrep.py:1304`), and `request_context` resets via `finally`. Cancelling `cache.put` in MemoryStore cannot occur between serialization and assignment; in Redis a cancel after the command was sent may still apply a complete entry, which is harmless. A cancel after a completed `cache.put` leaves the full geocode entry for the next run. |
| **Two runs overlapping** | Two concurrent misses for the same key both geocode and both write complete entries; last write wins, both responses are valid, only duplicate upstream geocoding occurs. See Nit below for the malformed-entry eviction race (cache loss only, no corruption). Concurrent calls with different locations normally use distinct keys; the existing key normalization collapses `"New York"`/`"NewYork"` (pre-phase behavior, `geocoding_service.py:464`). |

---

## 3. Findings

### F1 — Minor — Non-finite/out-of-range epochs and huge offsets escape `MalformedProviderPayloadError`

- **Location:** `mcp_weather/weather_service.py:474-481, 495-498, 516-521, 544-546`; `mcp_weather/shared/time_utils.py:51-65`.
- **Requirement / decision:** R3 (malformed daily core fails `internal_error`; wrong-type time malformed), D1 (`daily` core `daily.time` numeric list; malformed core split), D7 (malformed internal core maps to `internal_error`).
- **Failure scenario:** Provider returns HTTP 200 JSON containing a valid JSON number outside `datetime.fromtimestamp` range, e.g. `{"daily": {"time": [1000000000000000000000000000000], ...}}`, or `Infinity` (Python `json.loads`, called at `shared/http_utils.py:45`, accepts `Infinity`/`NaN` by default). `epoch_to_utc` calls `datetime.fromtimestamp(float(epoch), UTC)` (`shared/time_utils.py:55`) with no finite/range check; on this platform it raises `OverflowError`, not `ValueError`. `_build_daily_forecast` catches only `ValueError` (`weather_service.py:516-521`), and `_array_local_time` catches only `ValueError` (`495-498`); the same applies to `daily_epochs` for sunrise/sunset. Result: a malformed provider payload raises `OverflowError` instead of `MalformedProviderPayloadError`. Through the MCP tool, the kit still renders `internal_error`, so the public error code is unchanged, but the service contract and `test_daily_core_malformed_payloads_raise` classification break, and the tool logs `error_type='OverflowError'` as an unexpected error instead of malformed provider data. Likewise `utc_offset_seconds: 1e30` passes the finite check (`weather_service.py:478-480`) and raises `OverflowError` in `format_provider_date` (`shared/time_utils.py:65`).
- **Evidence:** Direct reproduction: `svc._build_daily_forecast({"time": [10**30]}, TZ, 0.0, 7, "metric")` raised `OverflowError: timestamp out of range for platform time_t`; `_build_daily_forecast({"time": [1797915600]}, TZ, 1e30, ...)` raised `OverflowError: Python int too large to convert to C int`. The new malformed-core test covers only `"bad-epoch"` and `True` (`tests/test_weather_service.py:1024-1054`), both of which hit the caught `ValueError` path; no non-finite/huge epoch or offset case exists.
- **How to expose:** Add cases to `test_daily_core_malformed_payloads_raise` with `daily.time=[10**30]`, `[float("inf")]`, `sunrise=[10**30]`, `sunset=[10**30]`, and `utc_offset_seconds=1e30`, asserting `MalformedProviderPayloadError` (and at the tool boundary `internal_error`). Check finiteness/range in `epoch_to_utc` (or catch `OverflowError`/`OSError` in the daily helpers) and validate `utc_offset_seconds`.

### F2 — Minor — Invalid `units` is rejected only after geocoding and a persistent cache write

- **Location:** `mcp_weather/weather_service.py:603-614` (daily; same ordering exists in `get_weather` at `673-685`), `mcp_weather/shared/units.py:164-178`, `mcp_weather/geocoding_service.py:466-490`.
- **Requirement / decision:** R2 (invalid enums rejected), D7 ("Signature validation: … invalid units -> `invalid_arguments`"; location request validation before any provider call), Phase 2 task 2.2 verification of invalid enums.
- **Failure scenario:** A direct service call `await service.get_daily_weather("Tallahassee", units="kelvin")` (possible from Python code or a future caller bypassing FastMCP's `Literal` validation) opens `ClientSession`, awaits `get_location_coordinates` (`weather_service.py:609-611`) — which on a cache miss makes the geocoding HTTP request and writes `LocationData` to the cache (`geocoding_service.py:486,489`) — and only then calls `resolve_unit_system` (`612-614`), which raises `ValueError("Invalid units")` (`units.py:176-177`). The call fails, but the geocoding cache has been populated for a request that should be rejected before any provider I/O; a retry repeats the same failure (or reads the cache entry). Normal MCP clients are protected by the `Literal` signature, so this is an internal-service side-effect ordering defect.
- **Evidence:** Reproduction with real `get_location_coordinates` and a fake `geocode_location`: `invalid units: ValueError Invalid units`, one geocode call, and `await store.get("tallahassee") is not None`. `test_daily_service_validates_location_and_days_before_network` (`tests/test_weather_service.py:1133-1141`) asserts `session.calls == []` only for bad location/days and never passes invalid `units`; `wire_weather` replaces `get_location_coordinates` (`tests/test_weather_service.py:308-324`), hiding the cache side effect.
- **How to expose:** Reject an explicit `units` value outside `{"metric","imperial","auto"}` before entering `request_context`/`ClientSession` and before geocoding (resolve `auto` only after geocoding); add a test calling the service with `units="kelvin"`, a fake session, and a memory cache asserting zero session calls and no cache entry.

---

## 4. Nits (one line each)

- **Nit — `mcp_weather/weather_service.py:474-481` (R3/D1):** `_parse_utc_offset_seconds` accepts any finite number, so a bad provider value such as `31536000` is accepted and silently shifts every `date` label by a year instead of raising malformed data; bound the offset range or reject implausible values.
- **Nit — `mcp_weather/geocoding_service.py:466-489` (D3, reused helper):** Concurrent read/delete/put on a malformed cached entry can delete a just-written valid entry from another call (A reads malformed, B deletes/geocodes/writes, A then deletes B's valid entry, then A's geocode fails); result is a cache miss/redundant upstream geocode, not wrong data; no concurrent test exists (`test_provider_errors.py:217-268` is sequential).
- **Nit — `tests/test_weather_service.py:308-324` (R2/R3 failure coverage):** Daily service tests and MCP contract tests replace the geocoding/cache boundary (`wire_weather` `fake_get_location`, `test_contract.py:169-186` `fake_daily_weather`), so cache hit/eviction/put-failure/cancellation behavior on the daily path is inferred only from phase-1 tests and never observed through `get_daily_weather`.
- **Nit — `tests/test_cache.py` / `tests/test_provider_errors.py` (failure coverage):** No cancellation or overlap test exercises the reused cache path used by daily; the failure map above relies on inspected wrapper semantics rather than an executing test.
- **Nit — `mcp_weather/features/daily_weather/tool.py:34` and `mcp_weather/features/daily_weather/models.py:26` (Task 2.3/D7):** Implementation uses `StrictInt` while task 2.3 states the exact signature `days: Annotated[int, Field(ge=1, le=16)] = 7`; tests pin rejection of `"7"`/`7.0`, so reconcile plan wording or signature.
- **Nit — `mcp_weather/features/daily_weather/instructions.md:121-123` (R9/Task 2.4):** Directs users to "the dedicated weather alerts tool" before phase 3 registers `get_weather_alerts`; naming the four-tool contract or qualifying availability would avoid a stale instruction between phases.
- **Nit — `tests/test_weather_service.py:1024-1054, 1086-1130` (R3/D1):** The malformed sunrise/sunset epoch branch (`weather_service.py:495-498`) and non-finite `utc_offset_seconds` branch (`479-480`) have no failing-path test; add one sentinel case each alongside F1.
