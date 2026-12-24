# Phase 04 contract review — R9, R10 (diff `4e30eb7..b11973c`)

Reviewed against `plan.md` (R9/R10, D7/D8/D9) and `phases/04-docs-release.md` tasks 4.1–4.4. I read the diff, the surrounding docs/models/tests, and ran the phase-04 test files (`.venv/bin/python -m pytest tests/test_docs.py tests/test_config.py tests/test_versions.py tests/test_client.py`: 30 passed). No Blockers or Majors found; open task 4.4 remains expectedly pending.

## 1. Promise inventory

### R9.1 — instructions / `service_description` guidance and wording tests
**Given** hourly/daily/alert/server instructions and `service_description`, **then** they require `get_weather_alerts` for warnings/safety/briefings, explain statuses, reject forecast all-clear, and geocoding documents `request_id`; `tests/test_docs.py` asserts this.
- Enforced in `mcp_weather/features/hourly_weather/instructions.md:66-75`, `daily_weather/instructions.md:53-61`, `weather_alerts/instructions.md:1-84`, `geocoding/instructions.md:16-21`, `mcp_weather/server.py:138-165`.
- Tests: `tests/test_docs.py:58-174` (`test_hourly_instructions...`, `test_geocoding_instructions...`, `test_daily_instructions...`, `test_alert_instructions...`, `test_alert_guidance_in_forecast_and_server_instructions`). Breaking wording fails these. Satisfied.

### R9.2 — docs/examples/version/decision-log/stale-patterns
**Given** docs/examples/version metadata, **then** README/QUICKSTART/config reference/client/examples/compose/K8s refs are updated; decision-log records the ADR-0002 departure/qualification; version is 0.5.0 with no stale patterns.
- Docs: `README.md:8-82, 413-531`, `QUICKSTART.md:6-61`, `mcp_weather/README.md:10-14`, `mcp_weather/features/README.md:7-12`, `examples/README.md:60-83`, `examples/kubernetes/README.md:59-65`, `examples/kubernetes/manifests/README.md:63-69`, `examples/kubernetes/manifests/mcp-dynamic/README.md:63-68`, `compose.yaml:10,20,41-44`, manifests `02-deployment.yaml:52-58`, `weather-mcp-mcp.yml:107-113`.
- Version metadata: `pyproject.toml:3`, `uv.lock:1242`, `config.py:13-16`/`__init__.py:22-25`, `AGENTS.md:54-58`.
- Tests: `tests/test_docs.py:196-364`; `tests/test_versions.py:27-40`; `tests/test_config.py:37-78`; `tests/test_client.py:26-43`. Satisfied except the gaps in F3–F5 below.
- Decision-log row: `docs/decision-log.md:7-9` qualifies the 2026-12-21/2026-12-22 rows; **no test enforces it** (finding F3).
- Delivery of the phase itself is **not, and cannot yet be, satisfied by this diff**: `04-docs-release.md:50-55` task 4.4 is unchecked and `docs/plans/2026-12-22-forecast-alerts-units/reviews.md` has no phase-04 entry/raw report; expected while this review is the first round, but see F1.

### R9.3 — eager/dynamic catalog
**Given** modes, **then** eager exposes exactly the four tools, dynamic exposes `search_tools`/`call_tool`/`get_instructions` and dispatches all four, eager remains default.
- Enforced in `mcp_weather/config.py:77-83`, `mcp_weather/server.py:95-104`; tests `tests/test_server.py:69-83`, `tests/test_contract.py:265-472`, `tests/test_config.py:9-33`. Satisfied.

### R10.1 — deterministic offline test suite
**Given** the suite, **then** R1–R9 details are covered with no live dependency.
- Existing suite under `tests/` (not modified except the files above); outbound guard `tests/conftest.py:36-44`, `tests/test_outbound_guard.py:10-70`; `testpaths = ["tests"]` (`pyproject.toml:80`) keeps the demo scripts out of collection. Verified present; not fully re-run here beyond phase-04 files.

### R10.2 — manual check record
**Given** `docs/demos/2026-12-22-forecast-alerts-units/README.md`, **then** Result, Machine, Versions, Who ran it, Commands, Observations cover hourly/daily, units/auto, variables, timezone/offset/provenance/request ID, and each attempted NWS lookup status.
- Record: `docs/demos/.../README.md:3-6` (header fields), `:8-51` (commands), `:57-93` (observations), `:97-108` (every live/fixture lookup with status), `:110-127` (size/geocoding/alert record). Live data is not used by tests. Satisfied (no automated enforcement — see F11, N2).

### R10.3 — fixture-backed output-size record
**Given** v0.4.0 worktree/venv and the new version against one local frozen fixture server, **then** both return 12 entries, new clock pinned, serialization exact, `<=4x` accepted, multi-alert and oversize mapped, no compact format.
- `docs/demos/.../fixture_check.py:27-67` (12-entry asserts, pinned clock, serialization), `:113-171` (size ratio/`<=4x`, multi/empty/unsupported/unavailable/oversize asserts), `fixture_server.py:36-148,231-336`, `legacy_client.py:15-40`, record `README.md:110-127`.
- Partially satisfied; findings F6–F8 on dataset transformation/observability/reuse.

### R10.4 / D8 — delivery and version/release metadata
- Release metadata delivered (`pyproject.toml:3`, `uv.lock:1242`, AGENTS relock command `AGENTS.md:54-58`, UA default `config.py:13-16`).
- Reviews/PR/owner handoff are task 4.4 (`04-docs-release.md:50-55`), not yet done; `AGENTS.md:9` prematurely asserts the plan is closed (F1).

## 2. Universal claims sweep

- **“no stale patterns” (R9) applied across README/QUICKSTART/examples/compose/module READMEs**: checked all changed docs. Found `README.md:341` still shows the old one-arg signature (`get_hourly_weather(location: str)`) (F4). Negative `v0.4.0` checks exist only for examples/compose (`tests/test_docs.py:302,325`), not README/QUICKSTART/module READMEs (F5).
- **“never” deterministic test input**: `tests/` never imports `docs/demos/*`; fixture server is loopback-only; live scripts are manual (verified by collection and imports).
- **“no live dependency”**: all `aiohttp.ClientSession` bindings covered by `tests/conftest.py:22-44` and `tests/test_outbound_guard.py:54-70`, including alerts.
- **“up to three uncached upstream requests”**: stated consistently in `README.md:61-67`, `QUICKSTART.md:59-61`, `examples/README.md:79-83`, `examples/kubernetes/README.md:62-65`, `examples/kubernetes/manifests/README.md:68-69`, `mcp-dynamic/README.md:66-68`, `compose.yaml:44`, alert instructions; matches code/tests from phase 3. One egress-list omission in QUICKSTART/mcp-dynamic README (N3).
- **“on close” / AGENTS status**: `plan.md:3` is `in-progress`, `plan.md:292` is `3/4`, `plan.md:265` says update AGENTS status on close, but `AGENTS.md:9` says closed (F1).
- **“qualifies both earlier provider rows”**: `docs/decision-log.md:9` explicitly qualifies the 2026-12-21 and 2026-12-22 rows; close-time row `:7` records the ADR disposition.
- **“each attempted NWS lookup status”** (R10): every attempted lookup in the record has a status (`README.md:99-108`), including empty success, unsupported, unavailable.
- **“all four tools”** lists: README `:10-19, :215-222`, QUICKSTART `:9-11`, instructions, server instructions. Deployment example READMEs do not list tools (deployment-focused; acceptable).

## 3. Observability

- The demo scripts and their assertions are never run by pytest/CI (`pyproject.toml:80`, `testpaths=["tests"]`), so `fixture_check.py`, `legacy_client.py`, `live_smoke.py`, and `fixture_server.py` can rot (private `_clock` access, fixture drift, changed payload shapes) without any CI signal; only a human rerun observes breakage (F6–F8).
- The new UA test observes the default only when `WEATHER_NWS_USER_AGENT` is unset in the harness environment, which it does not force (F2). Exposure: `WEATHER_NWS_USER_AGENT=custom/1 pytest tests/test_config.py::test_nws_user_agent_matches_installed_package_metadata`.
- The tzdata test cannot observe the “system tzdata absent” path on CI (ubuntu-latest has system tzdata); it only observes the pyproject string and a successful `ZoneInfo` construction (F9). Exposure: run `ZoneInfo` with `PYTHONTZPATH`/`reset_tzpath([])` pointing at an empty directory.
- The fixture check asserts `any(... "/v1/search")`/`any(... "/v1/forecast")` (`fixture_check.py:119-120,129-130`), so the record’s “exactly 2 fixture requests (one geocoding + one forecast)” and “never hit external network” claims are not observed by the script; a duplicate or extra external call would not fail it (F7).
- Correctness/size comparison is manual by design; the recorded numbers/commands are present.

## 4. Reuse and placement

Added items and their reuse/placement review:

- `tests/test_docs.py` new test functions (`:196-364`) — placed with existing doc tests correctly. Duplication noted in N4/N5.
- `tests/test_config.py::test_nws_user_agent_matches_installed_package_metadata` (`:61-69`) — duplicates the default-UA assertion already at `:47-49` and version assertion at `tests/test_versions.py:27`; only the metadata/`__version__` equality is new (N5). Also misses `monkeypatch.delenv` unlike `:46-50` and `:72-74` (F2).
- `tests/test_versions.py::test_tzdata_dependency_and_zoneinfo_are_available` (`:31-40`) — new guarantee; exact-string/brittle and non-observing fallback (F9).
- `tools/test_weather_mcp_client.py`: `EXPECTED_TOOLS`, `measurement_text`, `call_tool_data` (`:30-84`) — no equivalent existed in the old client; `extract_structured_content` rename coordinated with `tests/test_client.py:26-43`. Dynamic-mode incompatibility is N1.
- `docs/demos/.../fixture_server.py`: `FixtureServer`/`FixtureHandler`/`FixtureHTTP` — no equivalent HTTP fixture server exists in the repo; placement matches `docs/demos/README.md`. Payload fixtures duplicate existing test oracles (`tests/test_weather_alerts_service.py:48-116`, `tests/test_weather_service.py:157,249`) and each other (F7, N6).
- `docs/demos/.../fixture_check.py`: `new_version_hourly`, `legacy_hourly`, `alert_case`, `run` — placement correct; private `_clock` mutation when `WeatherService` already accepts `clock=` (`mcp_weather/weather_service.py:129-139`) (F6); alert field extraction duplicated in `live_smoke.py:26-46` and `tools/test_weather_mcp_client.py:190-195` (N6).
- `docs/demos/.../legacy_client.py` / `live_smoke.py` — necessary version-specific/summary scripts; `live_smoke.py` duplicates most of the four-tool call flow already in `tools/test_weather_mcp_client.py:122-212` (N6).

No architecture/security/persistence/concurrency/distributed-side-effect change is touched beyond the listed plan triggers (`architecture`, `public-contract`); the threaded fixture server is demo-only.

## 5. Findings

### Minor

**F1 — `AGENTS.md:9` declares the plan closed while phase 4.4 (review/reports/PR) is still open; the test cannot catch regression.**
- Requirement/decision: R9/R10 delivery, D8, `plan.md:265` (“Update `AGENTS.md` status on close”), task 4.4 (`04-docs-release.md:50-55`).
- Location: `AGENTS.md:9`; `tests/test_docs.py:328-332`.
- Failure scenario: `plan.md:3` is `status: in-progress` and `plan.md:292` is `3/4`, yet the always-loaded instructions say the v0.5.0 plan “is closed”. A fresh agent follows AGENTS.md, treats the plan as closed, skips loading it, and misses the remaining closeout requirements (issue-requested failure/scope lenses in `reviews.md`, fresh reports, `github-pr` PR, owner handoff). `test_agents_documents_ci_pinned_relock_command` would still pass even if the v0.5.0 status regressed to “open”, because `"closed"` is already satisfied by the earlier kit-plan sentence on the same line.
- Evidence: `AGENTS.md:9`; `plan.md:3,265,292`; `tests/test_docs.py:328-332`.
- Expose: update `AGENTS.md:9` only at close (after task 4.4); make the test assert the exact phrase or assert the v0.5.0 sentence contains `is closed`/not `open`.

**F2 — New UA-history test is environment-dependent.**
- Requirement: R9/D8 version/UA guarantee; task 4.2.
- Location: `tests/test_config.py:61-69` (contrast `:46-50` and `:72-74`).
- Failure scenario: Run the suite where the documented override is exported (`WEATHER_NWS_USER_AGENT=custom/1.0 pytest tests/test_config.py`); `WeatherAPIConfig()` reads the env value, and `test_nws_user_agent_matches_installed_package_metadata` fails even though the default derivation and package version are correct.
- Evidence: `tests/test_config.py:66-69` never clears `WEATHER_NWS_USER_AGENT`; the two neighbouring tests use `monkeypatch.delenv(..., raising=False)`.
- Expose: run `WEATHER_NWS_USER_AGENT=custom/1 pytest tests/test_config.py::test_nws_user_agent_matches_installed_package_metadata`; fix by adding `monkeypatch.delenv("WEATHER_NWS_USER_AGENT", raising=False)`.

**F3 — R9 decision-log ADR departure/qualification row has no test enforcement.**
- Requirement: R9 bullet 2; D7.
- Location: `docs/decision-log.md:7-9`; no assertion in `tests/test_docs.py`.
- Failure scenario: Deleting the added row(s) or reverting the qualification wording leaves the whole suite green, losing the recorded ADR-0002 departure that D7 requires. The plan explicitly says the phase must “verify the ADR-0002 departure/qualification row … qualifies both earlier provider rows”, and every other doc deliverable has a `test_docs.py` assertion.
- Evidence: `tests/test_docs.py` has no read of `docs/decision-log.md`.
- Expose: add a `test_docs.py` test asserting the decision-log contains the alert-unavailable row and a qualification of the 2026-12-21/2026-12-22 rows.

**F4 — `README.md:341` still documents the old one-argument `get_hourly_weather(location: str)` signature.**
- Requirement: R9 bullet 2 (docs updated to four-tool contract, no stale patterns).
- Location: `README.md:335-345`.
- Failure scenario: A reader or contributor copying the “MCP Tool Implementation” example builds a one-argument wrapper without `hours`/`units` and `Annotated` bounds, diverging from `mcp_weather/features/hourly_weather/tool.py:31-34`; no test catches it because `tests/test_docs.py:361-362` only rejects the exact old phrase `get_hourly_weather(location) and geocode_location`.
- Evidence: `README.md:341` vs `tool.py:31-34`.
- Expose: update the snippet to include `hours`/`units` (or use a generic placeholder); optionally assert the old signature string is absent in README.

**F5 — Stale-version assertion does not cover `README.md`, `QUICKSTART.md`, or module READMEs.**
- Requirement: R9 bullet 2 (“version metadata is 0.5.0 with no stale patterns”).
- Location: `tests/test_docs.py:302,325` (examples/compose only); positive-only checks at `:196-280,352-364`.
- Failure scenario: A stale reference such as “see the v0.4.0 docs” added to `README.md` or `QUICKSTART.md` passes the suite because their tests only assert positive terms; the examples/compose negative check does not apply. Smallest failure: add `v0.4.0` to README — tests stay green.
- Evidence: `tests/test_docs.py:196-280` has no `assert "v0.4.0" not in ...`; negative checks exist at `:302,325`.
- Expose: extend the negative `v0.4.0` assertion to README/QUICKSTART/module READMEs (as docstrings/demos legitimately mention v0.4.0 only outside those docs).

**F6 — `fixture_check.py` reaches into private `_clock` instead of the existing `clock=` injection.**
- Requirement: R10 output-size record; reuse/placement (D9/task 4.3).
- Location: `docs/demos/2026-12-22-forecast-alerts-units/fixture_check.py:34` vs `mcp_weather/weather_service.py:129-139`.
- Failure scenario: `WeatherService.__init__` already accepts `clock: Callable[[], datetime] | None`; assigning `service.weather_service._clock = ...` after `WeatherMCPService.initialize()` bypasses it. If `_clock` is renamed or wrapped, the assignment adds a dead attribute, the real clock is used, and the fixture’s 2026-12-22 epochs are filtered out, making the manual check fail (or, before the fixture date, silently vary with runtime); either way the script has no reliable contract with the service. There is also no test exercising the script.
- Evidence: `fixture_check.py:31-34`; `weather_service.py:129-139`.
- Expose: construct/inject via the supported `clock=` parameter (or add clock injection to `WeatherMCPService`) and optionally have a test import/run `fixture_check` against the fixture server.

**F7 — Fixture dataset is duplicated rather than “one dataset transformed by request parameters”; request accounting/isolated-network claims are not asserted.**
- Requirement: R10 bullet 3 / D9 (“from one dataset transformed by request parameters (`forecast_days` old ISO vs `forecast_hours`/`timeformat=unixtime` new)”, “geocoding never hits network”).
- Location: `fixture_server.py:36-148` (`_metric_payload` vs `_legacy_payload` duplicate temperatures/codes/probability arrays rather than deriving one dataset; `do_GET` branches only on `timeformat` at `:257`, never on `forecast_days`/`forecast_hours`), `fixture_check.py:119-120,129-130` (`any` only), record claims `README.md:112-116`.
- Failure scenario: Edit one payload function (e.g., adjust a weather code or add a field to the new-version payload) without mirroring the legacy payload; both versions still return 12 entries, the ratio is recomputed over non-equivalent datasets, and the recorded size comparison (and “same fixture values” claim) is no longer meaningful, yet the script still passes if the ratio stays `<=4x`. Likewise the script never asserts the exact 2-request count or request params (`forecast_days=1` vs `forecast_hours`), and never blocks outbound HTTP, so an extra external geocoding/forecast call would not be observed (the location assertion only proves the fixture result was used).
- Evidence: `fixture_server.py:36-41,125-147,257`; `fixture_check.py:119-131`; `README.md:112-116,119-122`.
- Expose: derive both responses from one record list sliced/shaped by request params (`forecast_days` vs `forecast_hours`/`timeformat=unixtime`), assert exact request paths/counts and recorded params, and install the test outbound guard (or assert only loopback URLs) around the fixture run.

**F8 — Duplicate fixture payloads between the demo server and the test suite drift silently.**
- Requirement: reuse (fixture/demo evidence consistency; no requirement ID beyond task 4.3/D9).
- Location: `docs/demos/.../fixture_server.py:151-228` vs `tests/test_weather_alerts_service.py:48-116` (`points_feature`, `alert_feature`, `alerts_collection`, `problem_payload`) and `tests/test_weather_service.py:157,249` (`provider_payload`, `daily_provider_payload`).
- Failure scenario: A contract change updates the test fixtures (e.g., new points/alert shape) but not the demo server; the manual fixture check then exercises a stale provider shape and produces evidence that no longer matches what the tests pin, with no failure anywhere.
- Evidence: `fixture_server.py:151-228`; `tests/test_weather_alerts_service.py:48-116`.
- Expose: either move shared payload builders to a test-support module imported by both (tests already sit beside each other) or add a minimal assertion that the demo payloads match the test oracles.

**F9 — `tzdata` test is brittle and does not observe the “system tzdata absent” fallback.**
- Requirement: task 4.2 (“ensure `tzdata` dependency/CI check if system tzdata is absent”), D9.
- Location: `tests/test_versions.py:31-40`.
- Failure scenario: Legitimate relabeling of the dependency (e.g., `tzdata>=2024.1,<2027` or `tzdata`) makes `test_tzdata_dependency_and_zoneinfo_are_available` fail though the requirement is met; conversely on CI with system tzdata, `ZoneInfo("America/New_York")` proves nothing about the `tzdata` package fallback. `assert ZoneInfo(...) is not None` is vacuous because the constructor either raises or returns a `ZoneInfo`.
- Evidence: exact string at `:35`; `:39-40`.
- Expose: assert any dependency starts with `tzdata`, and run `ZoneInfo` in a subprocess with `PYTHONTZPATH` pointing at an empty dir (or `reset_tzpath([])`) so the package fallback must satisfy the lookup.

**F10 — R10 manual record has no test pinning its required sections/status coverage.**
- Requirement: R10 bullet 2.
- Location: `docs/demos/2026-12-22-forecast-alerts-units/README.md`; no reference in `tests/`.
- Failure scenario: The record is deleted or truncated to drop `Result`/`Machine`/`Versions`/`Who ran it`/`Commands`/status rows; the suite stays green, and the PR template’s manual-check link can point at an incomplete record. This is cheap to pin even though the check itself is manual.
- Evidence: no `docs/demos/2026-12-22-forecast-alerts-units/README.md` read in `tests/test_docs.py`.
- Expose: add a `test_docs.py` check for the record’s required headings and presence of `success`/`unsupported`/`unavailable`/empty-success observations.

### Nits (one line each)

- **N1** `tools/test_weather_mcp_client.py:117-120` — `EXPECTED_TOOLS` fails against the documented `MCP_TOOL_DISCOVERY=dynamic` mode (`QUICKSTART.md:51-52`) because the script only lists direct tools; note eager-only or dispatch via `call_tool`/`get_instructions`.
- **N2** `docs/demos/2026-12-22-forecast-alerts-units/README.md:13,50` — the clean-checkout creation command is omitted and the unavailable-case “Client call:” is not an executable command, slightly short of `docs/demos/README.md`’s “commands … exactly”.
- **N3** `QUICKSTART.md:60-61` and `examples/kubernetes/manifests/mcp-dynamic/README.md:66-68` — egress list names `geocoding-api.open-meteo.com`/`api.weather.gov` but omits `api.open-meteo.com`, which forecast tools also call (cf. `examples/README.md:79-82`, `examples/kubernetes/README.md:62-65`).
- **N4** `tests/test_versions.py:39-40` — `assert ZoneInfo(...) is not None` is vacuous.
- **N5** `tests/test_docs.py:313-325` repeats compose variable asserts already in `:187-193`, and `tests/test_config.py:66-69` repeats default-UA/version asserts from `:47-49` and `tests/test_versions.py:27`, costing upkeep for no added protection.
- **N6** `docs/demos/.../live_smoke.py:26-46,122-212` duplicates the four-tool call/alert formatting in `tools/test_weather_mcp_client.py:122-212`, and alert field extraction is repeated in `fixture_check.py:94-109`; a field change needs three script edits.
- **N7** `tests/test_docs.py:332` — `"closed"` is also satisfied by the earlier kit-plan sentence, so it cannot distinguish the v0.5.0 plan’s status.
- **N8** `docs/demos/.../fixture_check.py:133-140` — when `--legacy-python` is omitted, `size_ok` is `None`, the `<=4x` acceptance is silently skipped and the script exits 0; print/assert the flag requirement for a full run.
- **N9** `tests/test_docs.py:196-255` — pinning exact prose fragments (`"Future-onset"`, `"malformed geocoding"`, `"bounded"`) makes benign rewording fail; acceptable under R9’s wording requirement, but keep the list minimal.
- **N10** `README.md:420` — `weather_alerts_service.py# NWS …` is missing a space before `#` in the tree.
