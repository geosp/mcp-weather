# Phase 04 implementation review — round 2 (failure lens)

Reviewed focused range `b11973cb5289d2979f410681085f21afc810e0c0..758815ad7bfdad388a8de150b8a05ddfbb289937` against `plan.md` (R9, R10, D2, D7, D8), `phases/04-docs-release.md`, `notes.md`, `AGENTS.md`, and the reused service/helper code. Ran the suite: **357 passed, 157 warnings**. Ran `fixture_check.py` against the existing v0.4.0 baseline venv: it reproduced **9177 / 3367 / 2.726x**, exact 2-request assertions, typed alert cases, and the valid-JSON oversize case. No files were edited.

## Failure-lens walkthrough

### A. `docs/demos/2026-12-22-forecast-alerts-units/fixture_check.py`

**Ordered awaits and side effects (`run`, `new_version_hourly`, `legacy_hourly`, `alert_case`):**
1. `run()` checks `mcp_weather.__version__`, constructs `FixtureServer` (binds `127.0.0.1:0`, starts daemon `serve_forever` thread), starts `patch("socket.getaddrinfo", side_effect=_loopback_only)`, and clears `fixture.requests`.
2. `new_version_hourly()`:
   - writes `WEATHER_API_URL`, `WEATHER_GEOCODING_URL`, `WEATHER_CACHE_BACKEND=none` to `os.environ`;
   - constructs `AppConfig()`, `WeatherMCPService(config)`, calls `service.initialize()` (`server.py:57-67`: NullStore cache, `GeocodingService`, `WeatherService`, `WeatherAlertsService`);
   - replaces `service.weather_service` with `WeatherService(config.weather_api, NullStore(), clock=lambda: FIXED_NOW_UTC)` (`weather_service.py:129-142`, including its own NullStore-backed `GeocodingService`);
   - creates the MCP app, enters `Client(app)`, awaits `client.call_tool("get_hourly_weather", ...)`;
   - inside the call: `get_location_coordinates` does cache read (NullStore), `geocode_location` (`geocoding_service.py:235-246`) awaits `session.get(/v1/search)`, bounded `read_provider_json` (`http_utils.py:16-28,31-53`), cache write (NullStore); then `_fetch_weather` (`weather_service.py:301-360`) awaits `session.get(/v1/forecast)` and bounded read;
   - returns; captures fixture requests; asserts exact paths/queries; asserts version, 12 entries, location.
3. `legacy_hourly()`:
   - `subprocess.run([legacy_python, legacy_client.py, port], check=True, timeout=120)` blocks the event loop while the child runs;
   - child `legacy_client.py` asserts `mcp_weather.__version__ == "0.4.0"`, sets fixture URLs and `WEATHER_CACHE_BACKEND=none`, initializes v0.4.0 service, patches `socket.getaddrinfo`, calls the v0.4.0 hourly tool against the fixture, returns JSON;
   - captures legacy fixture requests; asserts exact paths/queries, version `0.4.0`, 12 entries, location; compares overlapping hours/temperatures; computes size ratio.
4. `alert_case()` (five modes):
   - constructs explicit `WeatherAPIConfig`, `GeocodingService(..., NullStore())`, `WeatherAlertsService(..., clock=FIXED_NOW_UTC)`;
   - opens `async with ClientSession()`; awaits `get_weather_alerts`:
     - validates request, enters request context;
     - awaits `get_location_coordinates(..., use_cache=False)` (`weather_alerts_service.py:298-300`; `geocoding_service.py:463-489` confirms no cache read/write);
     - under `asyncio.timeout(15)` (`weather_alerts_service.py:316`) awaits points request (`_nws_json`, `weather_alerts_service.py:236-253`) and, if supported, alerts request, each bounded by `read_provider_json` and per-request 10s/5s timeouts (`weather_alerts_service.py:227-231,39-41`).
5. JSON is printed only at the end.

**Failure states:**
- **Before any state saved:** no persistent writes exist. Exceptions unwind `FixtureServer.__exit__` (`fixture_server.py:363-366`: `shutdown`, `server_close`, `join(timeout=5)`) and restore the socket patch. Env mutations are process-local; a fresh process sees shell env.
- **Death after last save before completion:** there is no save/checkpoint; all observations are in memory and printing happens only after every case succeeds. A crash loses earlier measurements, but no partial file is left.
- **Partly applied write:** env assignments are atomic; the only network "write" is the HTTP response, built before sending (`fixture_server.py:267-278`). Oversize writes suppress `BrokenPipeError`.
- **Prior-run state:** `WEATHER_CACHE_BACKEND=none` and explicit `NullStore()` in both parent and legacy child remove Redis/memory cache poisoning; URLs are overwritten for each run; ephemeral port avoids cross-run fixture collisions. Within a single Python process env is not restored, but the CLI exits.
- **Cancellation:** legacy child is now bounded by `timeout=120`; `__exit__` closes the fixture server. Ctrl-C while a fixture handler is writing can still produce a handler traceback if the socket resets rather than a clean broken pipe (Nit below).
- **Overlapping runs:** independent ephemeral fixture ports and processes; no shared files or cache stores. If `run()` is called twice in one process, env is overwritten and NullStore is recreated; safe.

### B. `fixture_server.py`

Handler thread appends `(path, query)` to `server.requests`, routes `/v1/search`, `/v1/forecast` (new `forecast_hours`/`timeformat=unixtime` vs legacy `forecast_days` without `timeformat`), then fixture alert routes; `_send_bytes` writes headers/body after building the body. No persistence beyond shared list; overlapping requests only append. `__exit__` shuts down and joins the server thread. If the client closes early, a handler may raise on `wfile.write` (only `BrokenPipeError` suppressed). No partial persistent state.

### C. `legacy_client.py`

Python version assert, env setup, service init, socket patch, `Client(app)` call, v0.4.0 fixture geocoding + forecast, JSON print. Process-local only; parent enforces 120s timeout; no persisted state. Prior-run state is isolated by `WEATHER_CACHE_BACKEND=none` and fixture URLs set by the parent/child.

### D. `live_smoke.py` and `tools/test_weather_mcp_client.py`

Both create an HTTP `Client`, await `list_tools()`, then sequential tool calls wrapped in `asyncio.wait_for`. No persistence. Cancellation/timeout can leave server-side requests in flight (server may still write geocoding cache or issue NWS requests); overlapping runs are read-mostly against one server. The failure mode of interest is client timeout versus server provider budgets (finding below). `tools/test_weather_mcp_client.py` now dispatches `call_tool` in dynamic mode using the confirmed kit contract `{"name": ..., "arguments": ...}`.

### E. `tests/test_versions.py`, `test_config.py`, `test_docs.py`

Read-only checks; `test_versions` spawns a subprocess with `zoneinfo.reset_tzpath([])` (no state, no timeout). `test_docs` reads repo files. No persistence.

### F. Persistent repo artifacts (plan/AGENTS/demo record/review state)

Resume state is the AGENTS line, plan/phase frontmatter, demo record, and review tracking; two mismatches below (plan-status test and demo record) affect what a resumed session or approver reads.

---

## Findings

### Major — `test_agents_status_matches_v050_plan_status` uses the wrong closed status value, so it fails when the plan is actually closed

- **Location:** `tests/test_docs.py:342-354`; compare `docs/plans/2026-12-21-mcp-service-kit-upgrade/plan.md:3`, `docs/plans/2026-12-22-forecast-alerts-units/plan.md:3`, `AGENTS.md:9`.
- **Requirement / decision:** R9 status documentation; phase task 4.4 / plan Rollout (`AGENTS.md` status updated on close).
- **Failure scenario:** The repository’s closed plan convention is `status: closed` (the completed 2026-12-21 plan uses `status: closed`; phase files use `status: done`). At plan close, `plan.md` becomes `status: closed` and `AGENTS.md` becomes “… is closed”. The test only treats `plan_status == "done"` as closed; for `closed` it enters the `else` branch and asserts `"is in progress" in tail and "is closed" not in tail`, both false. The close commit fails `test_docs.py` and CI; the only way to satisfy the test is to use the wrong plan status (`done`) instead of the repository’s `closed` value.
- **Evidence:** `tests/test_docs.py:351-354` (`if plan_status == "done": ... else: assert "is in progress" in tail and "is closed" not in tail`); `docs/plans/2026-12-21-mcp-service-kit-upgrade/plan.md:3` (`status: closed`); `AGENTS.md:9` currently says `is in progress`.
- **How to expose / fix:** Set `plan.md` to `status: closed` and `AGENTS.md` to “is closed” and run `uv run pytest tests/test_docs.py::test_agents_status_matches_v050_plan_status` — it fails. Treat `closed` (and define any other terminal statuses) as closed instead of `done`.

### Major — Demo record states commit `66a3449` and 354 tests, but the updated fixture observations/assertions come from the later fixed tree; the recorded commands do not reproduce them

- **Location:** `docs/demos/2026-12-22-forecast-alerts-units/README.md:5,10-24,29-36,65,117-137`; `tests/test_docs.py:366-384`; fixed scripts at `docs/demos/2026-12-22-forecast-alerts-units/fixture_check.py:133-222` and `fixture_server.py:234-250,320-323`.
- **Requirement / decision:** R10 manual-check record (R10 bullet 2; `docs/demos/README.md`: “Versions: the commit checked”, “Commands: what was run, exactly”); task 4.3.
- **Failure scenario:** A reader follows “clean checkout at commit `66a3449`” in the record. At `66a3449`, the test suite has **354** tests, and `fixture_check.py`/`fixture_server.py` lack the new assertions and features described in the observations: no exact 2-request/query assertions, no version assert, no non-loopback `getaddrinfo` block, and the oversize fixture sends invalid non-JSON (`b"x" * (2 MiB + 1)`). The newer observations (3367 bytes, 2.726x, exact request assertions, valid-JSON oversize, version asserts) and the 3 added tests exist only at `758815a` (current HEAD, **357 passed**). Further, the first command block ends with `cd /tmp/kilo/mcp-weather-clean` and the fixture block never changes back, so running the blocks sequentially from the recorded shell runs the old `66a3449` fixture script while the record reports the new results. `test_demo_record_has_required_fields_and_status_coverage` pins `9177`, `3367`, and `2.726` but does not tie them to the stated commit or verify the recorded commands can produce them.
- **Evidence:** `docs/demos/.../README.md:5` (`commit 66a3449`), `:10` (`clean checkout at commit 66a3449`), `:65` (`354 passed`), `:117-137` (new assertions/valid-JSON oversize claims); `:15` `git worktree add ... 66a3449`; `:34-35` fixture check without returning to the main checkout; `git show 66a3449:docs/demos/.../fixture_check.py` shows only `any(req["path"] ...)` checks and no timeout/version/query assertions; current `uv run pytest -q` reports 357 passed.
- **How to expose / fix:** Re-run the documented clean-check and fixture commands from the current fix commit (or record the exact fix commit), update `Versions` and the test count, make the fixture command run from the repository checkout (explicit `cd`/worktree root), and have the record/test tie the commit to the observed run rather than only pinning byte numbers.

### Minor — `live_smoke.py` still uses the 30s default timeout for hourly/daily/geocoding despite the stated fix

- **Location:** `docs/demos/2026-12-22-forecast-alerts-units/live_smoke.py:14-17,59,90,105,118,143`; server budgets `mcp_weather/weather_service.py:138`, `mcp_weather/geocoding_service.py:126`, `mcp_weather/weather_alerts_service.py:316`.
- **Requirement / decision:** R10 / task 4.3 live smoke verification; round-1 fix claim that hourly/daily 65s and geocode 35s were applied in both client and live smoke.
- **Failure scenario:** `call_data` defaults to `timeout=30.0`, and hourly, hourly-auto, Paris-auto, daily, and geocode calls pass no timeout; only alerts was changed to `timeout=50.0`. A provider response that takes 12s geocoding + 20s forecast (each within the server’s 30s per-request budgets, total 32s < 60s) returns success from the server but raises `asyncio.TimeoutError` in `live_smoke.py:15-16`, aborting the smoke before recording observations. Geocoding at 30s is also at the client/server timeout boundary.
- **Evidence:** `live_smoke.py:14` `timeout: float = 30.0`; unchanged call sites at `:59,100,etc`; only `:162` uses `timeout=50.0`; `weather_service.py:138` `ClientTimeout(total=30, connect=10)`; `geocoding_service.py:126` same; `weather_alerts_service.py:41,316` 15s NWS deadline after fresh geocoding.
- **How to expose / fix:** Run `live_smoke.py` against a loopback fixture that delays `/v1/search` and `/v1/forecast` past 30s combined; it fails. Raise the default/call timeouts to match the client script (65s hourly/daily, 35s geocode, 50s alerts) and add a small check or test that the call sites do not rely on the 30s default; existing `test_docs.py:387-401` only greps the client script and does not exercise `live_smoke` timeouts.

### Nits

- `tests/test_docs.py:366-384` — pins exact fixture byte/ratio strings (`9177`, `3367`, `2.726`) with no derivation from `fixture_check.py`; a legitimate fixture update forces synchronized manual edits and the test does not catch a stale record commit. Acceptable as a record pin, but brittle.
- `tests/test_versions.py:40-54` — the `zoneinfo` subprocess has no `timeout=` and `assert result.returncode == 0` is redundant after `check=True`; a hung import would hang the suite, and the return-code assertion adds no coverage.
- `docs/demos/2026-12-22-forecast-alerts-units/fixture_server.py:267-273` — `_send_bytes` suppresses only `BrokenPipeError`; a client reset during cancellation can still surface `ConnectionResetError`/traceback from the handler thread, harmless but noisy.
- `docs/demos/2026-12-22-forecast-alerts-units/fixture_check.py:33-36` and `legacy_client.py:21-24` — `_loopback_only` does not accept the `host=` keyword form of `socket.getaddrinfo`; current asyncio/aiohttp calls are positional, so this is only a future-call-shape fragility.
- `docs/plans/2026-12-22-forecast-alerts-units/phases/04-docs-release.md:9` and `docs/plans/2026-12-22-forecast-alerts-units/reviews.md` — the committed raw round-1 reports exist, but the phase frontmatter still says `impl_review: { status: none, rounds: 0, last: null }` and `reviews.md` has no phase-04 entry; a resuming session sees no round record until task 4.4 updates it (process bookkeeping only).

No outside-focused-range Blocker or Major found.
