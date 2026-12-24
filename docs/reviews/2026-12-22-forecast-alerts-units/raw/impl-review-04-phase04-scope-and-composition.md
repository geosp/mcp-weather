# Scope and composition review — phase 04

Reviewed range: `4e30eb7760d32ae227c4c03f182527ba2bf6412b..b11973cb5289d2979f410681085f21afc810e0c0`

No Blockers found. Findings below are ordered by severity.

## Major

### 1. `AGENTS.md` declares the v0.5.0 plan closed while the plan and phase 4 are still in progress

- **Location:** `AGENTS.md:9`, `docs/plans/2026-12-22-forecast-alerts-units/plan.md:292`, `docs/plans/2026-12-22-forecast-alerts-units/phases/04-docs-release.md:50-55`, `tests/test_docs.py:328-332`
- **Requirement:** R9 / phase 4 task 4.4 and plan Rollout (`plan.md:265`: "Update `AGENTS.md` status on close")
- **Evidence:** `AGENTS.md:9` says the v0.5.0 plan "is closed", while `plan.md:292` says phase 04 is `in-progress` with `3/4` tasks, and phase task 4.4 ("Run final implementation review ... fresh reports saved, Blocker/Major resolved ... prepare PR") is still unchecked. The new test `test_agents_documents_ci_pinned_relock_command` explicitly asserts `"closed" in text`, so the inconsistent state is now enforced by the test suite.
- **Failure scenario:** A fresh agent reads `AGENTS.md`, sees the active plan is closed, and skips loading the still-active plan/phase file; it can omit the final review, review-report saving, ADR closeout validation, and PR preparation required before the phase can actually close. A reviewer or owner reading the same line may approve a phase that has not completed its gate.
- **How to expose:** Inspect the three documents together; `pytest tests/test_docs.py::test_agents_documents_ci_pinned_relock_command` passes even though the plan is not closed. Change the test to assert consistency with the plan status (not merely the word `closed`) and keep `AGENTS.md` active/in-progress until task 4.4 completes.

## Minor

### 2. `test_nws_user_agent_matches_installed_package_metadata` leaks process environment state

- **Location:** `tests/test_config.py:61-69`
- **Requirement:** R10 / phase 4 task 4.2 (default NWS User-Agent matching package metadata)
- **Evidence:** The new test calls `WeatherAPIConfig()` without clearing `WEATHER_NWS_USER_AGENT` or disabling `.env` loading. The sibling tests at `tests/test_config.py:37-43` and `72-77` explicitly call `monkeypatch.delenv("WEATHER_NWS_USER_AGENT", raising=False)`.
- **Failure scenario:** Run with a deployment/developer environment containing `WEATHER_NWS_USER_AGENT=custom` (or a `.env` override); the test fails with `AssertionError: assert 'custom' == 'mcp-weather/0.5.0 ...'` even though the default derivation code is correct.
- **How to expose:** Run `WEATHER_NWS_USER_AGENT=custom uv run pytest tests/test_config.py::test_nws_user_agent_matches_installed_package_metadata`; it fails at `tests/test_config.py:67`. Add `monkeypatch.delenv(...)` / isolate dotenv before constructing `WeatherAPIConfig()`.

### 3. Output-size acceptance check can be skipped and does not verify the baseline version

- **Location:** `docs/demos/2026-12-22-forecast-alerts-units/fixture_check.py:56-67,113-140,190-194`; `docs/demos/2026-12-22-forecast-alerts-units/legacy_client.py:16-39`
- **Requirement:** R10 / decision D9 / phase 4 task 4.3 (`bytes <=4x v0.4.0`; v0.4.0 from tag `v0.4.0` in a temporary worktree/venv)
- **Evidence:** `--legacy-python` defaults to `None` (`fixture_check.py:192`); when omitted, `legacy_result` remains `None`, `size_ok` remains `None` (`:133-140`), no assertion fails, and `run()` exits successfully. `legacy_client.py:33-39` returns `bytes`, `count`, and `location` but never checks `mcp_weather.__version__ == "0.4.0"`.
- **Failure scenario:** Running `uv run python docs/demos/2026-12-22-forecast-alerts-units/fixture_check.py` with no baseline flag exits 0 and prints `"size_ok": null`, so a caller can treat the run as successful without performing the promised `<=4x v0.4.0` acceptance check. Passing a non-v0.4.0 interpreter is also not rejected as a baseline identity error; the script only gates on count/location.
- **How to expose:** Run the script without `--legacy-python` (observed: exit 0 with `size_ok: null`). Require the baseline for the acceptance mode or fail when `size_ok is None`; have `legacy_client.py` report and assert its package version, and assert the new version is `0.5.0`.

### 4. Fixture is not one dataset transformed by request parameters, and request parameters are not checked

- **Location:** `docs/demos/2026-12-22-forecast-alerts-units/fixture_server.py:36-148,247-261`; `docs/demos/2026-12-22-forecast-alerts-units/fixture_check.py:113-131`
- **Requirement:** R10 / decision D9 (`from one dataset transformed by request parameters (forecast_days old ISO vs forecast_hours/timeformat=unixtime new)`)
- **Evidence:** `_metric_payload()` (`fixture_server.py:36-122`) and `_legacy_payload()` (`:125-148`) are two separately hand-written dictionaries with duplicated values. The handler branches only on `query["timeformat"] == ["unixtime"]` (`:256-260`); it never inspects `forecast_days` or `forecast_hours`. `fixture_check.py:119-120,129-130` only checks `any(req["path"] == ...)`, not the recorded query parameters or request count.
- **Failure scenario:** A regression that changes the new request from `forecast_hours=hours+2` to another value, or stops sending `forecast_hours`, still receives the same 13-entry unixtime payload from the fixture and can pass the 12-entry assertion. Editing one payload without the other also silently compares different weather data rather than schema size. The current recorded values happen to match for the overlapping hours, but nothing enforces that.
- **How to expose:** Assert `forecast_hours`/`forecast_days` query values and exact request counts in `fixture_check.py`; generate both response shapes from a shared raw dataset keyed by `forecast_days`/`forecast_hours`; compare the overlapping hourly values/times returned by v0.4.0 and v0.5.0.

### 5. Verification client timeouts are shorter than the server’s combined provider budget

- **Location:** `tools/test_weather_mcp_client.py:75-84,175-177,206-208`; `docs/demos/2026-12-22-forecast-alerts-units/live_smoke.py:14-17,161-163`
- **Requirement:** R10 / decision D2 (NWS overall deadline and fresh geocoding request path)
- **Evidence:** `GeocodingService` uses `ClientTimeout(total=30, connect=10)` (`mcp_weather/geocoding_service.py:126`), and `WeatherAlertsService` applies its 15s overall deadline after fresh geocoding (`mcp_weather/weather_alerts_service.py:39-41,298-316`), so an alert call can legitimately take up to about 45s. The tool client waits only 25s for alerts (`tools/test_weather_mcp_client.py:175-177`), only 10s for geocoding (`:206-208`), and `live_smoke.py` waits 30s (`live_smoke.py:14-17,161-163`).
- **Failure scenario:** A slow fresh geocoding request plus an NWS timeout produces the valid typed `unavailable` result on the server at ~44s, but the verification client aborts first with `asyncio.TimeoutError` (or reports “server not responding”), so the manual outage path never observes the promised typed status. The geocoding section can likewise time out at 10s before the server’s 30s provider timeout.
- **How to expose:** Use >45s client waits for alert/geocoding checks, or separate the client timeout from the server’s provider budgets. Existing tests use fake sessions with short delays and do not exercise these client wrappers against the real timeouts.

### 6. Test client assumes eager discovery and fails the documented dynamic mode

- **Location:** `tools/test_weather_mcp_client.py:30-35,117-120`
- **Requirement:** R9 (dynamic mode exposes `search_tools`/`call_tool`/`get_instructions` and discovers/calls all four)
- **Evidence:** The script builds `EXPECTED_TOOLS` from direct tool names (`get_hourly_weather`, `get_daily_weather`, `get_weather_alerts`, `geocode_location`) and returns `False` when any direct name is absent. In dynamic mode, `client.list_tools()` exposes the wrapper tools, as documented in `QUICKSTART.md:51-52` and asserted in `tests/test_contract.py:419`.
- **Failure scenario:** Starting the documented dynamic server (`MCP_TOOL_DISCOVERY=dynamic`) and running `./test-mcp.sh` exits at `tools/test_weather_mcp_client.py:117-120` with “Missing expected tools”, before exercising any of the four tools.
- **How to expose:** Run the client against a dynamic-mode server; it fails at the catalog check. Either detect dynamic mode and use `search_tools`/`call_tool`/`get_instructions`, or state that the script requires eager discovery and add an explicit diagnostic.

### 7. Kubernetes manifest README still shows an Open-Meteo-only architecture

- **Location:** `examples/kubernetes/manifests/mcp-dynamic/README.md:99-107` (new NWS configuration text at `:63-68`)
- **Requirement:** R9 (examples/Kubernetes docs updated for the four-tool contract and NWS egress)
- **Evidence:** The architecture diagram still ends at `Open-Meteo API` and omits `api.weather.gov`; the new paragraph added to the same README says alert lookups need up to two `api.weather.gov` requests and egress to it. `tests/test_docs.py:283-325` only checks that `api.weather.gov` appears somewhere in the file, which now passes because of the paragraph.
- **Failure scenario:** A reader following the architecture diagram provisions egress/network policy for Open-Meteo only and omits `api.weather.gov`; alert calls then return typed `unavailable` in the deployment, contrary to the diagram’s completeness.
- **How to expose:** Compare the diagram with the new egress paragraph; strengthen the docs test to check the architecture block or assert NWS appears in the diagram.

## Nits

- **Nit** — `docs/demos/2026-12-22-forecast-alerts-units/fixture_server.py:286-292`: the “oversize” body is `b"x" * (2 MiB + 1)`, which is invalid JSON, so the fixture check would still report `unavailable` if the 2 MiB cap were removed and JSON decoding failed; use valid JSON >2 MiB to actually test cap enforcement (the unit test at `tests/test_weather_alerts_service.py:759-783` already covers valid exact/over-cap JSON).
- **Nit** — `docs/demos/2026-12-22-forecast-alerts-units/fixture_check.py:119-120,129-130`: the counter check only asserts `any` search/forecast path, not the one-geocoding-plus-one-forecast count claimed in `README.md:112-114`; assert exact path counts to catch duplicate or extra provider calls.
- **Nit** — `README.md:341`: the tool-registration snippet still shows `async def get_hourly_weather(location: str)`, omitting `hours`/`units`; update or label it as a simplified example under the v0.5.0 contract.
- **Nit** — `README.md:386`: the dynamic-discovery option lists only `search_tools`/`call_tool`, omitting `get_instructions`, although R9 and `QUICKSTART.md:51-52` include it.
- **Nit** — `docs/demos/2026-12-22-forecast-alerts-units/README.md:44-50`: the unreachable-NWS observation gives only `# Client call: get_weather_alerts(...)` rather than an exact runnable client command required by `docs/demos/README.md:11`; record the actual client invocation/script command.
- **Nit** — `docs/decision-log.md:7`: the “Close-time ADR review” row is recorded while phase task 4.4 (final review and close) is still open; mark it provisional or finalize it after task 4.4.
- **Nit** — `docs/decision-log.md:8` / `examples/kubernetes/manifests/mcp-dynamic/02-deployment.yaml:30-34` and `examples/kubernetes/weather-mcp-mcp.yml:38-39,86-90`: the decision says release examples use `v0.5.0`, but both Kubernetes manifests still default to `master`/an unpinned Git reference; clarify that README pinning instructions are the release path or pin the examples.
- **Nit** — `README.md:32-34`: the sentence groups `forecast_source`/`data_source` under “Responses” generally, though geocoding and alert responses do not carry those fields; scope the sentence to forecast responses (alerts have `provider`/`coverage`, as the same sentence notes).
