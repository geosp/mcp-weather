# Review report

No Blockers found.

## Major

### M1 · No task or test removes existing raw upstream-body logging or verifies log correlation/redaction
- **Where:** `docs/plans/2026-12-22-forecast-alerts-units/plan.md` R8 and D5; `phases/01-shared-hourly.md` tasks 1.1, 1.3, 1.4; Risk “Correlation/error leakage”.
- **What is wrong:** R8 requires “no secret/raw upstream text leaks” and D5 says log helpers include `request_id` and “never include raw upstream bodies or secrets”, but the plan assigns no task to change the existing raw-body log statements and no test checks logs. The existing providers log raw response bodies on non-200 responses:
  - `mcp_weather/weather_service.py:205-208` (`text = await resp.text()` then `extra={"response": text[:200]}`)
  - `mcp_weather/geocoding_service.py:229-232` (same pattern)
  Existing tool/service logs also lack `request_id` (`weather_service.py:317`, `geocoding_service.py:184-186`, `features/hourly_weather/tool.py:34-39`). Existing `tests/test_provider_errors.py:58-66` only asserts the `ToolError` message excludes the sentinel body; it never uses `caplog`. A planned implementation can add response `request_id` while leaving raw upstream text in logs and still pass the listed verifications.
- **Test needed:** Guarantee at risk: no raw upstream text in logs and per-call log correlation across service/tool logs. Plausible failure: an upstream 502 body containing sensitive text is logged, or log records omit `request_id`, while wire-error tests remain green. Existing tests miss it because they assert only exception messages. Smallest check: fake a non-200 provider response with a sentinel body, invoke the tool, and assert the sentinel is absent from `caplog.text` and that log records carry the returned `request_id`.

### M2 · Dynamic-mode verification cannot “list four tools” and contradicts the existing discovery behavior
- **Where:** `phases/03-alerts.md` task 3.3 (“eager/dynamic contract tests list four tools”); `plan.md` R9.
- **What is wrong:** R9 says “Given eager and dynamic modes, when listing tools, then the catalog exposes exactly `geocode_location`, `get_hourly_weather`, `get_daily_weather`, and `get_weather_alerts`”. In dynamic mode the kit exposes `search_tools`, `call_tool`, and `get_instructions` instead of the service tools before discovery (`mcp_service_kit/discovery.py:27-31`, `mcp_service_kit/server.py:265-270`); the existing dynamic test asserts `get_hourly_weather` is absent from `list_tools()` (`tests/test_contract.py:137-157`). Task 3.3’s verification would fail against the kit or force the implementer to break dynamic discovery and ADR-0001’s eager-default with opt-in rule.
- **Fix:** State the eager scenario as exactly four tools, and the dynamic scenario as the discovery interface exposing/calling all four through `call_tool`, with `search_tools` finding each tool and eager remaining the default.

## Minor

### m1 · `country_code` is added to `LocationData` but no task populates it from geocoding or validates it
- **Where:** `plan.md` D3/Assumptions; `phases/01-shared-hourly.md` task 1.1.
- **What is wrong:** D3 says `auto` resolves via `country_code` with legacy country-name fallback, and D4/Assumptions add optional `country_code` to `LocationData`, but no task updates `GeocodingService.geocode_location()` to copy `result["country_code"]` from the provider response (`mcp_weather/geocoding_service.py:376-382` constructs `LocationData` without it). The cache therefore only ever stores legacy entries without `country_code`. Also, the repo’s stated validation rule requires `LocationData` to validate complete records through `LocationInfo` (`docs/decision-log.md:7`), while `LocationInfo` (`mcp_weather/shared/models.py:61-78`) has no `country_code`; a malformed cached `country_code` would bypass validation and could break `auto` resolution.
- **Fix:** Add a task/verification for provider-to-`LocationData` `country_code` mapping, `to_dict`/`from_dict` round-trip, and malformed `country_code` handling (or validate it in `LocationInfo`/a shared record model).

### m2 · D4’s `CurrentConditions` inventory omits `uv_index` required by R4/D6
- **Where:** `plan.md` R4 (`plan.md:98-100`), D6 (`plan.md:177-182`), `notes.md` D1/D4/D6 (`notes.md:24-31, 109-114, 141-145`).
- **What is wrong:** R4 says current and hourly records include UV index; live-probe notes list `uv_index` among selected current variables and D6 maps `uv_index` without restricting it to hourly, but D4’s explicit `CurrentConditions` additions list only `weather_code`, `is_day`, `cloud_cover`, `rain`, `showers`, `snowfall`. A reader following D4 D4’s model inventory can omit current UV index while still matching the listed tasks.
- **Fix:** Add `uv_index` to `CurrentConditions` in D4 and the phase 1 model tests (or explicitly qualify that UV index is hourly-only and reconcile R4).

### m3 · R4’s “preserve existing null/missing semantics” conflicts with the new null behavior and makes `weather` nullable without documenting the contract change
- **Where:** `plan.md` R4 (`plan.md:98-101`), D4 (`notes.md:125-126`), Assumptions (`plan.md:198-207`).
- **What is wrong:** R4 says records preserve existing “null/missing semantics”, but existing code substitutes defaults for missing data: `weather_service.py:245` and `:284-286` default a missing weather code to `0` → `"Clear sky"`, and `weather_service.py:242` defaults a missing wind direction to `0` → `"N"` via `_format_wind_direction` (`:160-164`). D4 changes missing weather codes to `weather_code: null` / `weather: null`; this also changes `HourlyForecast.weather` from required `str` (`mcp_weather/features/hourly_weather/models.py:71`) to nullable values, while the Assumptions only calls out additive fields and timestamp format changes. The plan does not specify whether missing `WindDirection.degrees` yields nullable cardinal, `"Unknown"`, or `"N"` when reusing the existing formatter.
- **Fix:** State the intended missing/unknown weather and wind-direction values, and record the nullable `weather`/schema change in Assumptions/decision notes.

### m4 · ADR-0002 provider-failure contract is changed for alerts without recording the ADR conflict under Open questions
- **Where:** `plan.md` D7 (`plan.md:188`; `notes.md:160-163`), `docs/adrs/0002-typed-tool-outputs-and-structured-errors.md:20-24, 29-30`.
- **What is wrong:** ADR-0002 says provider failures raise fixed safe `ToolError`s with `from None` and that “Adding a provider failure branch requires using the fixed service-unavailable messages”; D7 instead makes alert provider timeouts/HTTP/network/malformed responses return a typed `WeatherAlertsResponse` with `status: unavailable` and `alerts: null`. The plan makes this change deliberate, but its Open questions list is “None” and it does not explicitly note this departure from ADR-0002 or propose superseding/updating it.
- **Fix:** Record the exception in the plan/decision log or add a superseding ADR note for the alerts availability contract.

### m5 · R7’s “`unavailable` or typed failure” is ambiguous against R5/D7
- **Where:** `plan.md` R7 (`plan.md:118-123`), R5 (`plan.md:103-108`), D7 (`plan.md:184-189`).
- **What is wrong:** R7 says network/timeout/5xx/malformed coverage or alerts yield “`unavailable` or typed failure without all-clear”, while R5 and D7 specify the single contract: `status: unavailable`, `alerts: null`. “or typed failure” could be implemented as a raised `ToolError`, making the scenario non-testable as written and inconsistent with D7.
- **Fix:** Make R7 say explicitly `status: unavailable` and `alerts: null` for those failures.

### m6 · Phase 1 task 1.5 names a non-existent “`README.md` doc-scan list”
- **Where:** `phases/01-shared-hourly.md` task 1.5 (`phases/01-shared-hourly.md:56-59`).
- **What is wrong:** The verification says “`README.md` doc-scan list includes the updated instructions”, but `README.md` has no doc-scan list; the existing scan list is `LAUNCH_DOCS` in `tests/test_docs.py:6-15`, and the README only has a project-structure listing. An implementer following the task may edit the wrong file or miss adding the instruction path to the actual scan list.
- **Fix:** Point to `tests/test_docs.py` `LAUNCH_DOCS` and separately name the README structure section if that is also to be updated.

### m7 · Outbound HTTP guard extension is only in Risks, not in any task
- **Where:** `plan.md` Risk “Network-reaching/flaky tests” (`plan.md:217`); `phases/03-alerts.md` task 3.2 verification (`phases/03-alerts.md:29-37`).
- **What is wrong:** `tests/conftest.py:34-40` patches only the modules `mcp_weather.weather_service`, `mcp_weather.geocoding_service`, and `mcp_weather.features.geocoding.tool`, and `tests/test_outbound_guard.py:7-14` hardcodes the same modules. No phase task says to add the new alert service/tool module to those lists; only Risks mentions extending the guard. New alert tests that accidentally create a real `ClientSession` could attempt outbound HTTP.
- **Fix:** Add the alert module(s) to `tests/conftest.py` and `tests/test_outbound_guard.py` as a task 3.2 requirement, with a guard self-test.

### m8 · R1 “short arrays yield nulls” versus “malformed core data fails” is undefined against existing behavior
- **Where:** `plan.md` R1 (`plan.md:73-79`), `notes.md` D1 (`notes.md:41-45`), `mcp_weather/weather_service.py:261-293`, `tests/test_weather_service.py:83-84`.
- **What is wrong:** R1/D1 distinguish “short arrays yield nulls” from “missing/wrong-type core structures fail as malformed provider payloads”, but do not say where the line is. Existing code treats a missing `time` key as an empty forecast (`_build_hourly_forecast({}) == []`, asserted by `test_build_hourly_forecast_returns_empty_without_times`), whereas “malformed core data fails” could require `internal_error`. This makes the R1 scenarios ambiguous to implement and test.
- **Fix:** Specify which arrays/structure are core (for example, missing/non-list `hourly.time` or `current`) and which shorter value arrays yield indexed nulls; update the old empty-forecast test expectation accordingly.

### m9 · R5 alert location/geocoding error behavior and outage isolation have no named verification
- **Where:** `plan.md` R5 (`plan.md:103-108`), D7 (`plan.md:156-163`); `phases/03-alerts.md` task 3.3 (`phases/03-alerts.md:38-41`).
- **What is wrong:** R5 requires invalid locations and geocoding failures to keep structured `tool_error`, and alerts to be independent of forecasts. Task 3.3 says the verification validates schema/status states and correlation, but does not name a `get_weather_alerts` test for invalid location/geocoding `ToolError` or a test that an alert-provider outage leaves forecast tools working. Existing contract tests parametrize invalid locations only over `get_hourly_weather` and `geocode_location` (`tests/test_contract.py:160-163`) and upstream `ToolError`s only over those two tools (`tests/test_contract.py:233-254`). A broad exception catch in the new alerts provider could turn geocoding failure into `unavailable` and still pass all listed alert-status tests.
- **Fix:** Add contract tests for both existing `tool_error` cases on `get_weather_alerts` and for an alert outage while a forecast call still succeeds.

### m10 · Phase 4.4’s “contract/failure/scope” review conflicts with the project’s `small` implementation-review profile
- **Where:** `phases/04-docs-release.md` task 4.4 (`phases/04-docs-release.md:38-42`); `docs/reviews/README.md:8-18`.
- **What is wrong:** The project review profile says “Implementation review: the contract lens only” and additional lenses require the owner to ask for them. Task 4.4 calls for a “contract/failure/scope implementation review”, implying three implementation review lenses without an owner waiver recorded in `reviews.md`.
- **Fix:** Align the task with the contract-lens-only profile, or record an explicit owner request/waiver for the extra lenses.

### m11 · Phase `delivers` lists claim requirements that are completed only in later phases
- **Where:** `phases/01-shared-hourly.md:7`, `phases/02-daily.md:7`, `phases/03-alerts.md:7`, `phases/04-docs-release.md:7`.
- **What is wrong:** Phase 1 lists `delivers: [R1, R2, R4, R8]`, but R2’s daily tool half is not delivered until phase 2 and R8’s alert fields/logs until phase 3. Phase 2 also lists R2/R8, and phase 3 lists R9 even though R9’s docs/version/live verification are phase 4. A phase gate treating `delivers` as “this phase completes the requirement” would approve a phase while part of the listed requirement cannot be met yet.
- **Fix:** Clarify that `delivers` lists requirements advanced by the phase, or list only requirements fully completed in that phase and mark the partial ones in task text.

### m12 · Alert and provider tests do not specify a test for raw upstream log redaction or correlated log records (outside existing wire-error assertions)
- **Where:** R8 (`plan.md:125-130`), D5 (`notes.md:128-137`), Risk “Correlation/error leakage” (`plan.md:216`), phase verifications.
- **What is wrong:** The same gap as M1 also affects the planned verification scope: task 1.3’s verification mentions provider error classification, task 3.2 mentions no raw upstream text only in the task prose, and no verification names a `caplog` assertion for either forecast or alert providers. The risk section promises “redaction tests”, but no task or phase verify line creates them.
- **Fix:** Add explicit redaction/correlation assertions (see M1) and include them in the phase verify lines.

## Nits

- `plan.md` Summary (`plan.md:23`): “The catalog stays four tools” is false for the current codebase; it currently exposes two tools (`mcp_weather/server.py:96-98`, `tests/test_contract.py:100`) and will become four.
- `notes.md` D1 (`notes.md:32-35`): lists daily `precipitation_hours` as a selected variable, but D4’s `DailyForecast` inventory (`notes.md:115-120`) and R3 omit it; either add the field or drop it from the selected variables to avoid requesting/dropping an unused variable.
- `mcp_weather/features/geocoding/instructions.md:15-20`: the geocoding tool description does not mention the new `request_id`, and no task updates it after phase 1 task 1.4 adds that field to `GeocodingResponse`.
- `notes.md` D7 (`notes.md:164-166`): “then matching `id`/provider order” is ambiguous about whether equal severity/urgency alerts are tie-broken by `id` or kept in provider order; state the exact deterministic tie-break.
- `phases/04-docs-release.md` task 4.3 (`phases/04-docs-release.md:31-37`): verification only requires “observed results/limitations”; the project manual-check format also requires result, machine, versions, who ran it, and exact commands (`docs/demos/README.md:5-12`).
- `phases/02-daily.md` task 2.2 and `phases/03-alerts.md` task 3.2: they say to add `retrieved_at` but do not explicitly wire the injected UTC clock from phase 1 task 1.1 into daily/alert services, so frozen-clock tests for R8 may be omitted.
- `notes.md` D4 (`notes.md:121-124`): alert field mapping is described by semantic names (“area”, “instructions”, “sender name”, “source URL/ID”) without the exact JSON/model property names from NWS (`areaDesc`, `instruction`, `senderName`, `web`, `id`, `messageType`), which leaves contract-test expectations open to interpretation.