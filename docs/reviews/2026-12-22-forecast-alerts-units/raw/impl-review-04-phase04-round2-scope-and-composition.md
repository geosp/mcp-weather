## Scope review — phase 04 round 2

Reviewed focused range `b11973c..758815a` (whole phase diff `4e30eb7..b11973c` as context). No Blockers found.

### Major

#### 1. `AGENTS.md` status test rejects the repository's actual closed-plan status

- **Location:** `tests/test_docs.py:342-354`
- **Requirement / decision:** R9/R10 closeout; `plan.md:265` ("Update `AGENTS.md` status on close"); phase 4 task 4.4; prior plan convention `docs/plans/2026-12-21-mcp-service-kit-upgrade/plan.md:3` (`status: closed`).
- **Failure scenario:** Phase 4 task 4.4 completes and the plan is closed using the repository's only existing convention: `plan.md` frontmatter becomes `status: closed` and `AGENTS.md:9` says the v0.5.0 plan "is closed". `test_agents_status_matches_v050_plan_status` reads `plan_status == "closed"`, takes the `else` branch, and asserts `"is in progress" in tail and "is closed" not in tail`. Both fail. The required `uv run pytest` gate cannot pass at the exact closeout state the test exists to protect; the implementer must either change the plan to a non-conventional `status: done` or leave `AGENTS.md` saying "in progress".
- **Evidence:** `tests/test_docs.py:351-354` only treats `plan_status == "done"` as closed; `docs/plans/2026-12-21-mcp-service-kit-upgrade/plan.md:3` uses `status: closed`; current plan uses `status: in-progress`.
- **How to expose:** Set `docs/plans/2026-12-22-forecast-alerts-units/plan.md:3` to `status: closed`, set `AGENTS.md:9` to "is closed", and run `uv run pytest tests/test_docs.py::test_agents_status_matches_v050_plan_status`; it fails. Treat `{"done", "closed"}` as closed.

### Minor

#### 2. The focused range fixes the verification-client timeout budget only for alerts, leaving `live_smoke.py` hourly/daily/geocode at 30s

- **Location:** `docs/demos/2026-12-22-forecast-alerts-units/live_smoke.py:14,59,90,105,118,143`
- **Requirement / decision:** R10 manual live check; D2/D8 timing bounds; round 1 scope finding "client timeouts shorter than the server's combined provider budget". The focused range changes only `live_smoke.py:162` (alerts to `50.0`); `call_data` default remains `30.0` for hourly, hourly-auto, France-auto, daily, and geocode.
- **Failure scenario:** Server geocoding `ClientTimeout(total=30, connect=10)` (`mcp_weather/geocoding_service.py:126`) plus forecast `ClientTimeout(total=30, connect=10)` (`mcp_weather/weather_service.py:138`) permits a successful hourly/daily call at ~35-60s. With a provider where geocoding takes 25s and forecast 10s, the server returns `success` at ~35s, while `live_smoke.py` aborts at 30s with `TimeoutError` and discards the run. Geocode with a 30s provider response races the 30s client timeout exactly.
- **Evidence:** `live_smoke.py:14` (`timeout: float = 30.0`), calls at `:59,90,105,118,143` omit `timeout`; only `:162` passes `timeout=50.0`; `tools/test_weather_mcp_client.py:80,138,168,194,229` uses 65/65/50/35.
- **How to expose:** Run `live_smoke.py` against a local fixture that delays `/v1/search` 25s and `/v1/forecast` 5s; hourly aborts at 30s although the server would succeed. Raise `call_data` default to cover 60s for forecast calls and pass explicit ~65s/35s values matching the tool client.

#### 3. Manual record still names commit `66a3449` and 354 tests although its fixture numbers and tests were changed in this range

- **Location:** `docs/demos/2026-12-22-forecast-alerts-units/README.md:5,10,65,129`
- **Requirement / decision:** R10 manual check record (`Versions`, `Commands`, reproducible fixture-backed output-size record); notes D9; phase 4 task 4.3.
- **Failure scenario:** A reader checks out the recorded commit `66a3449` and reruns the recorded fixture command: that revision's fixture server uses `[10.7 + i * 0.7 for i in range(12)]` for legacy wind speeds, producing the previous **3423**-byte baseline and **2.681x** ratio, not the recorded **3367** / **2.726**. The focused commit changed the legacy payload to a slice of `_base_dataset()` (where `wind_speed_10m` uses `10.0 + i * 0.7`, serialising 56 bytes shorter) and updated the record and `tests/test_docs.py:378-380`, but left the recorded revision and "354 passed" clean-checkout observation unchanged; the new focused-range tests are not covered by the recorded test count. The record mixes measurements from different revisions under one `Versions` commit.
- **Evidence:** `README.md:5,10,65` still say commit `66a3449`/354 passed; `README.md:129` now says `3367`/`2.726`; `fixture_server.py:56,157` now derives legacy wind values from `_base_dataset()`; the old payload at `b11973c` yielded 3423/2.681 as recorded there.
- **How to expose:** Check out the recorded commit and run the recorded fixture-check command; observe 3423/2.681 instead of 3367/2.726. Update the record's commit/version and clean-checkout observations to the final phase HEAD (or record per-section revisions).

#### 4. Fixture-check request assertions still leave `timezone`, coordinates, and unit parameters unverified

- **Location:** `docs/demos/2026-12-22-forecast-alerts-units/fixture_check.py:142-156`
- **Requirement / decision:** R10 fixture-backed comparison ("serving both Open-Meteo forecast and `/v1/search` geocoding responses from one dataset transformed by request parameters"); notes D9; D1 (request sends resolved IANA timezone); round 1 finding "request params unverified" marked fixed as "exact request paths/query params/counts asserted".
- **Failure scenario:** The new check verifies only paths, geocoding `name`, and forecast `timeformat`/`forecast_hours`/absence of `forecast_days`. It never asserts the new request's `timezone`, `latitude`/`longitude`, or unit parameters (`temperature_unit`, `wind_speed_unit`, `precipitation_unit`), and the fixture server ignores them (`fixture_server.py:286-295`) while always returning the hard-coded America/New_York metric dataset. A regression sending `timezone=auto`, wrong resolved coordinates, or wrong unit params still gets the same fixture data and passes the whole fixture check (hours/temperatures/size); the unit tests cover some of these (`tests/test_weather_service.py:371-373`), but the focused fixture integration does not observe them.
- **Evidence:** `fixture_check.py:142-156` asserts only `name`, `timeformat`, `forecast_hours`, `forecast_days`/`timeformat` absence; `fixture_server.py:286-295` routes without validating or using those parameters.
- **How to expose:** Change the expected request params in a copy of the script or mutate the service to send `timezone=auto`; the fixture check still passes. Assert `timezone == ["America/New_York"]`, coordinates, and unit params for the new request (and the v0.4.0 expected geocoding/forecast params).

### Nits (one line each)

- `tools/test_weather_mcp_client.py:124-126` — dynamic detection checks only `call_tool` presence and direct-tool absence; it does not verify `search_tools`/`get_instructions` promised by R9 dynamic, so a malformed dynamic catalog still passes the client script (contract tests cover it).
- `tests/test_docs.py:342-354` — the status test reads only `plan.md` frontmatter, not the phase table at `plan.md:292` or phase 04 status/task 4.4, so a prematurely closed plan with an in-progress phase could still satisfy it.
- `tests/test_docs.py:366-382` — pins exact measured byte literals `9177`/`3367`/`2.726` from a manual run, so any fixture adjustment requires editing both the record and this test; brittle but acceptable for recorded evidence.
- `docs/demos/2026-12-22-forecast-alerts-units/fixture_server.py:290-293` — the forecast handler branches only on presence of `forecast_hours`/`forecast_days`, not their values; `fixture_check.py` externally pins `14`/`1`, so low risk.
- `docs/demos/2026-12-22-forecast-alerts-units/legacy_client.py:37` — installs the loopback guard by global assignment after service/app construction and never restores it; harmless in the subprocess, but in-process reuse would leave `socket.getaddrinfo` patched.
- `tests/test_versions.py:46` — `assert result.returncode == 0` is redundant after `subprocess.run(..., check=True)`.
- `docs/demos/2026-12-22-forecast-alerts-units/fixture_check.py:34-36` — the loopback guard covers `socket.getaddrinfo` only; a future helper using a direct socket connect to a literal non-loopback IP would bypass it, though all current provider paths use aiohttp's resolver.
- `docs/plans/2026-12-22-forecast-alerts-units/plan.md:10,296` — the close-time ADR review decision is already recorded while `impl_review: none` and task 4.4 remain open; harmless if the close-time ADR decision is final, but a later disposition change would leave the permanent log/plan date stale.
