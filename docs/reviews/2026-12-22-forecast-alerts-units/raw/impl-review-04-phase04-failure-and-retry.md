# Phase 04 failure-lens review

Reviewed diff `4e30eb7..b11973c` in `/home/geo/develop/projects/mcp-weather`. Read `plan.md`, `phases/04-docs-release.md`, `notes.md`, `AGENTS.md`, `CLAUDE.md`, and the reused helpers the scripts depend on (`server.py`, `geocoding_service.py`, `weather_service.py`, `weather_alerts_service.py`, `shared/http_utils.py`, `config.py`, `__init__.py`). Ran the existing suite: `354 passed, 157 warnings`, matching the demo record. No files were modified.

## 1. Long-running units and their await / side-effect order

### A. `docs/demos/2026-12-22-forecast-alerts-units/fixture_check.py` (with `fixture_server.py`, `legacy_client.py`)

Ordered awaits and side effects:
1. `sys.path.insert` (`fixture_check.py:18`); imports.
2. `FixtureServer()` binds `127.0.0.1:0` (`fixture_server.py:317`); `__enter__` starts a daemon `serve_forever` thread (`:319,329-331`).
3. `fixture.requests.clear()` (`fixture_check.py:116`).
4. `new_version_hourly(base)` (`:117`): writes `os.environ["WEATHER_API_URL"]` / `WEATHER_GEOCODING_URL` (`:28-29`); `AppConfig()` reads env (`:30`, including `WEATHER_CACHE_BACKEND`); `WeatherMCPService.initialize()` builds cache/services (`:32`; `server.py:69-90`); sets private `service.weather_service._clock` (`:34`); `create_mcp_app` (`:35`); `async with Client(app)` (`:36`); `await client.call_tool(...)` (`:37-39`) → `WeatherService.get_weather` opens `ClientSession` (`weather_service.py:688`), `await get_location_coordinates` → `await cache.get` (`geocoding_service.py:467`), `await geocode_location` → `await session.get(geocoding_url)` (`:236`) hitting fixture `/v1/search` (`fixture_server.py:250,253-255`), `await read_provider_json` (`:246`, bounded by `http_utils.py:16-28`), `await cache.put` (`:489`); then `await _fetch_weather` → `await session.get(weather_url)` (`weather_service.py:335`) hitting fixture `/v1/forecast` (`fixture_server.py:256-261`) → bounded read; returns; session closes.
5. `assert any(...)` for `/v1/search` and `/v1/forecast` (`fixture_check.py:119-120`).
6. Optional legacy: clear requests (`:126`); blocking `subprocess.run(...)` with no timeout (`:58-63`); child `legacy_client.py` sets its own env (`legacy_client.py:18-19`), initializes v0.4.0 service, calls the tool against the fixture; assertions (`fixture_check.py:129-131`).
7. Size ratio assert (`:136-140`).
8. Five `alert_case` calls (`:142,155,159,164,168`): explicit `WeatherAPIConfig`, `GeocodingService(..., NullStore())`, `WeatherAlertsService(clock=...)`; `async with ClientSession` (`:83`); `await get_weather_alerts` → validation, `request_context`, `await geocoding...get_location_coordinates(use_cache=False)` (`weather_alerts_service.py:298-300`; no cache read/write at `geocoding_service.py:466,488`), fixture `/v1/search`; `async with asyncio.timeout(15)` (`weather_alerts_service.py:316`) → `await _nws_json(points)` then `await _nws_json(alerts)` (`:242-253`, per-request timeouts `:227-231`); typed result asserted (`fixture_check.py:85`).
9. `json.dumps(...)` printed only at the end (`:194`).

Failure states:
- **Before any state saved:** no persistent writes; an exception exits `with FixtureServer`, running `shutdown/server_close/join` (`fixture_server.py:333-336`). Process env mutations persist for the life of the process; any results already computed are discarded because printing happens only at the end.
- **Death after last save:** no save/checkpoint exists. Nothing partial to corrupt.
- **Partial write:** env assignments are atomic; no files are written. The only large write is the fixture's oversize response (`fixture_server.py:286-293`).
- **Prior-run state:** env is not restored, and `AppConfig()` inherits `WEATHER_CACHE_BACKEND`; with Redis reachable, the fixture geocoding result is written under key `tallahassee,fl,usa` (`geocoding_service.py:464,489`), so a rerun cache-hits and skips `/v1/search`, failing `assert any(...)` (`fixture_check.py:119,129`). See F2.
- **Cancellation:** `subprocess.run` blocks the event loop without a timeout (`:58-63`), so a hung legacy child hangs the check and cannot be cancelled. See F4.
- **Overlapping runs:** ephemeral port (`fixture_server.py:317`) makes two runs independent unless Redis is shared (F2). `requests` list is appended from handler threads without a lock (`:250`), but this script is sequential.

### B. `fixture_server.py` handler/server

- Handler thread appends to shared `requests` (`:250`), routes, writes JSON (`:237-245`), serves new vs legacy payload by `timeformat` (`:257-261`), and writes `2 MiB + 1` bytes for `nws-oversize` (`:286-293`). `__exit__` shuts down and joins (`:333-336`).
- If the client stops reading after the 2 MiB cap, `wfile.write` in the handler thread can raise `BrokenPipeError` (stderr noise only, no state). Oversize body is not JSON (F5). No persisted state.

### C. `docs/demos/2026-12-22-forecast-alerts-units/live_smoke.py`

- `async with Client(transport)` (`:56`), `list_tools` (`:57`), then `call_data` for hourly (`:59`), hourly auto (`:90`), France auto (`:105`), daily (`:118`), geocode (`:143`), four alert lookups (`:161-164`); each uses `asyncio.wait_for` (`:14-17`), which cancels the client call on timeout. Summary is printed only at the end (`:172`).
- No persistence; overlapping runs are read-only. On timeout or tool error the run aborts mid-way, discarding earlier observations, while the server-side request may continue (alerts still issues NWS requests; forecasts may still write the geocoding cache). See F3.

### D. `tools/test_weather_mcp_client.py`

- Transport/Client (`:102-104`), `list_tools` timeout 10 s (`:110`), `call_tool_data` with `wait_for` for hourly (`:126-128`, 15 s), daily (`:153-155`, 15 s), alerts (`:175-177`, 25 s), geocode (`:206-208`, 10 s); `TimeoutError` caught at `:223-225` → prints "Timeout - server not responding", returns `False`; other exceptions `:226-231`.
- No persistence; overlapping runs independent. Cancellation leaves server work in flight; see F3.

### E. Offline tests added/updated

- `tests/test_docs.py:196-364`: pure file reads; `test_alert_guidance...` (`:149-173`) constructs `WeatherMCPService(config)` without network. No state.
- `tests/test_config.py:61-69`: constructs `WeatherAPIConfig()` from env; ambient `WEATHER_NWS_USER_AGENT` is prior state it reads (F7).
- `tests/test_versions.py:29-40`: reads `pyproject.toml`, metadata, `ZoneInfo`. No state.

### F. Repo artifacts (`pyproject.toml`, `uv.lock`, docs, `AGENTS.md`, `decision-log.md`, plan files)

- Persistent writes are atomic per commit; `uv.lock` revision 5 matches the CI-pinned uv 0.13.5 (`.github/workflows/ci.yml:32`). Resume state is the concern: `AGENTS.md:9` claims the plan is already closed while `plan.md:3,292` and `phases/04-docs-release.md:3,9,50` say in-progress with task 4.4 open (F1), and the close-time ADR row is recorded before task 4.4 (F8).

## 2. Findings

### F1 — Major: `AGENTS.md` marks the plan closed while phase 04 is still in-progress; resume reads it first and may skip the remaining gate

- **Location:** `AGENTS.md:9`; `tests/test_docs.py:328-332`; `docs/plans/2026-12-22-forecast-alerts-units/plan.md:3,292`; `docs/plans/2026-12-22-forecast-alerts-units/phases/04-docs-release.md:3,9,50-55`.
- **Requirement / decision:** R9 (docs/instructions status), phase task 4.4 foot fact: AGENTS.md says "Update this line whenever a plan closes"; task 4.4 (final implementation review, close-time ADR decision, PR) is unchecked and `impl_review: none`.
- **Concrete failure scenario:** After an interruption before task 4.4, the next session follows "Read this first: AGENTS.md" (`AGENTS.md:11-16`) and sees "the v0.5.0 forecast/alerts/units plan ... is closed" (`AGENTS.md:9`). It then skips the active plan and final implementation review / PR gate, or an approver treats the plan as already closed while `plan.md` still says `in-progress` and task 4.4 is open. The test that supposedly enforces this does not: `test_agents_documents_ci_pinned_relock_command` asserts `"closed" in text` independently of the plan name; the older `mcp-service-kit` sentence already contains "is closed", so the assertion passes even if the new plan's status is corrected to in-progress or removed.
- **Evidence:** `AGENTS.md:9` ("the v0.5.0 forecast/alerts/units plan in `...` is closed"); `plan.md:3` `status: in-progress`; `plan.md:292` `| 04 | ... | in-progress | 3/4 |`; `04-docs-release.md:3` `status: in-progress`, `:9` `impl_review: { status: none ... }`, `:50` `- [ ] 4.4 ...`.
- **How to expose / fix:** Set the status line to in-progress until 4.4 is checked and the plan closes; change the test to match the plan path and status on the same line/statement (e.g., regex on `2026-12-22-forecast-alerts-units.*is closed`) so an unclosed plan cannot satisfy it via the older plan's "closed".

### F2 — Minor: Fixture scripts inherit ambient cache/env state; a Redis-backed prior run makes the check fail and poisons a shared cache

- **Location:** `docs/demos/2026-12-22-forecast-alerts-units/fixture_check.py:28-32,116-131`; `legacy_client.py:18-19`; `mcp_weather/server.py:69-90`; `mcp_weather/geocoding_service.py:464,467,489`.
- **Requirement / decision:** R10 / notes D9 and task 4.3 (deterministic fixture-backed check; "geocoding never hits network").
- **Concrete failure scenario:** The developer has `WEATHER_CACHE_BACKEND=redis` (documented in `README.md` and compose) and a reachable Redis. Run 1 of `fixture_check.py` stores the fixture geocoding record under key `tallahassee,fl,usa` (`geocoding_service.py:464,489`), and leaves `WEATHER_API_URL`/`WEATHER_GEOCODING_URL` set to the now-closed fixture port. Run 2: `new_version_hourly` constructs `AppConfig()` from inherited env (`fixture_check.py:28-30`), `get_location_coordinates` reads the cached `Fixture Tallahassee` entry (`geocoding_service.py:467-483`), no `/v1/search` request is sent, and `assert any(req["path"] == "/v1/search" ...)` (`fixture_check.py:119`, and legacy `:129`) fails even though nothing in the product is wrong. Separately, a real server sharing that Redis now returns the fixture record name ("Fixture Tallahassee") for Tallahassee. The legacy subprocess inherits the same env (`legacy_client.py:18-19`).
- **Evidence:** `fixture_check.py:28-32` (`os.environ[...] = ...`, `config = AppConfig()`, `service.initialize()`), `:119,129`; `server.py:73-82` (Redis selected from `config.cache.backend`); `geocoding_service.py:463-489` (key derived from location; cache read/write).
- **How to expose:** Set `WEATHER_CACHE_BACKEND=redis` with a local Redis, run `fixture_check.py` twice (or pre-populate the key), observe the second run fail at `:119`. Smallest fix: force `WEATHER_CACHE_BACKEND=none`/`memory` (or build `AppConfig(cache=CacheConfig(backend="none"))`) in `new_version_hourly` and the legacy child, and restore/isolate env.

### F3 — Minor: Client script timeouts are shorter than the server-side request lifetimes they wait on

- **Location:** `tools/test_weather_mcp_client.py:75-84,126-128,153-155,175-177,206-208`; `docs/demos/2026-12-22-forecast-alerts-units/live_smoke.py:14,59,118,143,161-163`; helpers `mcp_weather/geocoding_service.py:126`, `mcp_weather/weather_service.py:138`, `mcp_weather/weather_alerts_service.py:41,227-231,298-300`.
- **Requirement / decision:** R9/R10 and task 4.1/4.3 (client script exercises the four-tool contract and records live behavior).
- **Concrete failure scenario:** The server's own bounds allow geocoding up to `ClientTimeout(total=30, connect=10)` (`geocoding_service.py:126`), forecast up to `ClientTimeout(total=30, connect=10)` (`weather_service.py:138`), and alerts up to a fresh geocoding call *plus* a 15 s NWS overall deadline (`weather_alerts_service.py:299-300,316,40`) — i.e. up to 60 s for hourly/daily and 45 s for alerts. The test client waits only 15 s (hourly/daily), 25 s (alerts), 10 s (geocode); `live_smoke.py` waits 30 s default and 30 s for alerts. Input: a provider/fixture that delays geocoding by 12 s and NWS by nothing, or geocoding by 21 s and NWS 5 s. Outcome: the client cancels and prints `Timeout - server not responding` / raises, returning `False` or aborting the smoke, although the tool would return success; for alerts the server keeps making NWS requests after the client disconnects, and for forecasts it may still write the geocoding cache after cancellation. The existing tests only grep the client file for strings (`tests/test_docs.py:335-349`); no test runs the client against a delaying fixture, so this is unverified.
- **Evidence:** timeouts above; `tools/test_weather_mcp_client.py:175-177` (`timeout=25.0`), `:206-208` (`timeout=10.0`), `:79` (`timeout: float = 15.0`); `live_smoke.py:14` (`timeout: float = 30.0`), `:162` (`timeout=30.0`).
- **How to expose / fix:** Run the client against a fixture server that delays `/v1/search` 12 s (geocode) or delays geocoding 21 s for alerts; it fails now. Make client deadlines cover the server's documented/inter-request bounds (e.g., geocode ≥ 35 s, hourly/daily ≥ 65 s, alerts ≥ 45 s plus margin) or align server/geocoding timeouts.

### F4 — Minor: Legacy baseline subprocess has no timeout and blocks the event loop

- **Location:** `docs/demos/2026-12-22-forecast-alerts-units/fixture_check.py:56-67`.
- **Requirement / decision:** R10 / task 4.3 (reproducible fixture-backed comparison); failure lens: cancellation while waiting.
- **Concrete failure scenario:** `legacy_hourly` uses `subprocess.run(..., check=True, capture_output=True, text=True)` with no `timeout=`. If the v0.4.0 interpreter hangs (e.g., a broken editable install or a stalled import/network), the parent process blocks the event loop indefinitely; Ctrl-C/asyncio cancellation cannot interrupt the child, and `FixtureServer.__exit__` (`fixture_server.py:333-336`) is never reached to close the listener until the child exits. The recorded check hangs instead of failing with a diagnosable error.
- **Evidence:** `fixture_check.py:58-63` (no `timeout`); `:113-116` (runs inside `asyncio.run`).
- **How to expose / fix:** Add `timeout=` to `subprocess.run` (or use `asyncio.create_subprocess_exec` with `wait_for`), and have a test/kill path that leaves the fixture server closed.

### F5 — Minor: Fixture `nws-oversize` uses a non-JSON body, so the demo cannot distinguish the 2 MiB cap from a JSON-decode failure

- **Location:** `docs/demos/2026-12-22-forecast-alerts-units/fixture_server.py:286-293`; `fixture_check.py:168-171`.
- **Requirement / decision:** R10 (fixture-backed oversize behavior), R6/R7/D2 (2 MiB cap → `unavailable`, never truncated).
- **Concrete failure scenario:** The fixture sends `b"x" * (2 MiB + 1)` with `Content-Type: application/geo+json`. The service's `read_provider_json` raises `MalformedProviderPayloadError` both when the size cap trips (`http_utils.py:24-26`) and when JSON decoding fails (`:44-47`); `WeatherAlertsService` maps both to `unavailable` with `coverage.supported=True` and the points metadata (`weather_alerts_service.py:406-427`). Therefore, if the 2 MiB cap were removed or bypassed, `fixture_check.py:168-171` would still pass with the identical observation, and the demo record's ">2 MiB ... never truncated" entry does not prove the cap. The guarantee is covered offline by valid-JSON cap tests (`tests/test_weather_alerts_service.py:760-783`), so this is a weakness in R10's fixture evidence, not in the server.
- **Evidence:** `fixture_server.py:287` (`body = b"x" * (2 * 1024 * 1024 + 1)`); `http_utils.py:8,16-28,44-47`; `weather_alerts_service.py:357,406-427`; `tests/test_weather_alerts_service.py:762-783` (valid JSON exact-cap success and cap+1 failure).
- **How to expose / fix:** Send a valid FeatureCollection padded to >2 MiB and assert `unavailable`; additionally the existing unit test already catches a missing cap, so wire the fixture case to a valid body.

### F6 — Minor: Demo record's commands and fixture assertions are not reproducible on a fresh machine or rerun

- **Location:** `docs/demos/2026-12-22-forecast-alerts-units/README.md:10-22,28,50`; `fixture_check.py:119-120,129-130`; format rule `docs/demos/README.md:11` ("what was run, exactly, and the input used").
- **Requirement / decision:** R10 / notes D9 and task 4.3 ("commands recorded", fixture-backed comparison), demo format.
- **Concrete failure scenario:**
  1. The first recorded command runs `git -C /tmp/kilo/mcp-weather-clean checkout --detach 66a3449` (`README.md:13`) but the record never includes the clone/fetch that creates `/tmp/kilo/mcp-weather-clean`; on a fresh machine this fails at command 1. It also assumes the full history/tag `v0.4.0` is present.
  2. `git worktree add --detach /tmp/kilo/mcp-weather-v040 v0.4.0` (`README.md:28`) fails on a second run or retry when that path already exists (no cleanup/prune/`--force` recorded), and the venv remains at a fixed path shared across runs.
  3. The unavailable-NWS observation (`README.md:47-50`) records `# Client call: get_weather_alerts(location="Tallahassee, FL, USA")` as a comment, not a runnable command, so the observation cannot be re-executed as recorded.
  4. The record claims "each made exactly 2 fixture requests" (`README.md:112-114`), but the script only asserts `any(req["path"] == ...)` for `/v1/search` and `/v1/forecast` (`fixture_check.py:119-120,129-130`); a duplicated or extra request would not fail the check and the recorded claim is not enforced.
- **Evidence:** quoted lines above; `fixture_check.py` only prints `fixture_requests_new`/`fixture_requests_legacy` counts (`:174-175`) without asserting them.
- **How to expose / fix:** Record self-contained clone + `uv sync` steps, use `git worktree remove --force`/unique temp paths, give an executable command for the unreachable-NWS check, and assert the expected request paths/count (`len(...) == 2` or path set equality) in `fixture_check.py`.

### F7 — Minor: New UA/version test is not isolated from ambient `WEATHER_NWS_USER_AGENT` and hardcodes the version twice

- **Location:** `tests/test_config.py:61-69` (contrast `:37-44`); `tests/test_versions.py:27-28`.
- **Requirement / decision:** Task 4.2 (assert default `nws_user_agent` derives from package version/metadata).
- **Concrete failure scenario:** Run `WEATHER_NWS_USER_AGENT=agent/1.0 pytest tests/test_config.py::test_nws_user_agent_matches_installed_package_metadata` (or have it exported in a shared shell/profile). `WeatherAPIConfig()` reads that env var (config is `BaseSettings` with `env_prefix="WEATHER_"`, `config.py:52,71-74`), so the new test fails with `agent/1.0 != mcp-weather/0.5.0 ...` even though the default derivation is correct. The sibling test `test_nws_config_defaults_and_env_overrides` explicitly `monkeypatch.delenv`s all three `WEATHER_NWS_*` variables (`:37-44`); the new test does not. It also asserts the literal `"0.5.0"`, duplicating `test_versions.py:28` so the next version bump must update two tests.
- **Evidence:** `tests/test_config.py:66-69` (`WeatherAPIConfig().nws_user_agent` compared without env deletion); `config.py:52,71-74`.
- **How to expose / fix:** Add `monkeypatch.delenv("WEATHER_NWS_USER_AGENT", raising=False)` and/or derive the expected version from `metadata.version("mcp-weather")` instead of the literal; the current failure is reproducible with the env var set.

### F8 — Minor: Close-time ADR decision is recorded before the plan's own ADR review / task 4.4

- **Location:** `docs/decision-log.md:7`; `docs/plans/2026-12-22-forecast-alerts-units/plan.md:10` (`adr_review: null`); `phases/04-docs-release.md:9,50-55`.
- **Requirement / decision:** D7/D8 and phase task 4.4 ("record close-time ADR review/superseding-ADR decision"; "fresh reports are saved, Blocker/Major resolved").
- **Concrete failure scenario:** If the process stops after this diff and resumes at task 4.4, the permanent project decision log already states "Close-time ADR review for the v0.5.0 plan: ... no superseding ADR is opened" (`decision-log.md:7`), while the plan still has `adr_review: null`, `impl_review: none`, and task 4.4 unchecked. A resuming session/approver sees the ADR question as already decided in the permanent log and may not record or revisit the close-time ADR review in task 4.4; if the final review later changes the disposition, the log contains a stale decision with no plan-side record to correct.
- **Evidence:** `decision-log.md:7`; `plan.md:10`; `04-docs-release.md:9,50-55`.
- **How to expose / fix:** Record the close-time ADR row only when task 4.4 runs (or update `adr_review` and the plan's Decision log in the same commit that records the decision); a reviewer can verify commit order/plan frontmatter.

## Nits

- `fixture_check.py:34` — mutates private `WeatherService._clock` although `WeatherService` already accepts `clock=` (`weather_service.py:129-139`) and `WeatherAlertsService` accepts `clock=` (`weather_alerts_service.py:219`); a rename would leave the real clock active and fail the fixture check confusingly.
- `examples/kubernetes/manifests/mcp-dynamic/README.md:66-68` — egress list for alerts omits `api.open-meteo.com` even though the same deployment's hourly/daily tools need it (`examples/README.md:78-81`, `examples/kubernetes/README.md:62-64` list all three); readers configuring egress from this file may block forecasts.
- `fixture_server.py:286-293` — if the client closes after the 2 MiB cap, the handler thread's `wfile.write` can raise `BrokenPipeError` and print a traceback to stderr; harmless noise for the check but avoidable by ignoring write errors around the oversize response.
- `tools/test_weather_mcp_client.py:117-120` — checks only missing expected tools, not extra tools, so an unexpected catalog entry is silently accepted in the smoke summary; R9 exactness is covered by `tests/test_contract.py`, not by this script.
- `fixture_check.py:189-194` — results are only printed after every case succeeds, so a failure in a later `alert_case` discards earlier computed size/geocoding measurements; no state is persisted, so this is only diagnostic convenience.
