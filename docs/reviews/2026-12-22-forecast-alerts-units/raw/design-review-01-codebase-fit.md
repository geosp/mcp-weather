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
- **What is wrong:** R9 says “Given eager and dynamic modes, when listing tools, then the catalog is exactly `geocode_location`, `get_hourly_weather`, `get_daily_weather`, and `get_weather_alerts`”. In dynamic mode the kit exposes `search_tools`, `call_tool`, and `get_instructions` instead of the service tools before discovery (`mcp_service_kit/discovery.py:27-31`, `mcp_service_kit/server.py:265-270`); the existing dynamic test asserts `get_hourly_weather` is absent from `list_tools()` (`tests/test_contract.py:137-157`). Task 3.3’s verification would fail against the kit or force the implementer to break dynamic discovery and ADR-0001’s eager-default with opt-in rule.
- **Fix:** State the eager scenario as exactly four tools, and the dynamic scenario as the discovery interface exposing/calling the four through `call_tool`, with `search_tools` finding each tool and eager remaining the default.

## Minor

### m1 · `country_code` is added to `LocationData` but no task populates it from geocoding or validates it
- **Where:** `plan.md` D3/Assumptions; `phases/01-shared-hourly.md` task 1.1.
- **What is wrong:** D3 says `auto` resolves via `country_code` with `LocationData` gaining optional `country_code` in D4/Assumptions, but no task updates `GeocodingService.geocode_location()` to copy `country_code` from the provider response (`mcp_weather/geocoding_service.py:376-382` constructs `LocationData` without it), so `auto` would always use fallback or metric. Also the repo’s rule requires `LocationData` to validate complete records through `LocationInfo` (`docs/decision-log.md:7`), while `LocationInfo` has no `country_code`; a malformed cached `country_code` would bypass validation.
- **Fix:** Add a task/verification for provider `country_code` mapping, validation, `to_dict`/`from_dict` round-trip, and malformed `country_code` handling.

### m2 · D4’s `CurrentConditions` inventory omits `uv_index` required by R4/D6
- **Where:** `plan.md` R4; notes `D1/D4/D6`.
- **What is wrong:** R4 says current and hourly include UV index; notes list current `uv_index` among selected variables and D6 maps it without restricting to hourly, but D4’s explicit `CurrentConditions` additions list only `weather_code`, `is_day`, `cloud_cover`, `rain`, `showers`, `snowfall`. A reader following D4 can omit current UV index while matching listed tasks.
- **Fix:** Add `uv_index` to `CurrentConditions` in D4 and phase 1 model tests (or qualify hourly-only and reconcile R4).

### m3 · R4 “preserve existing null/missing semantics” conflicts with new null behavior and nullable `weather`
- **Where:** `plan.md` R4; `notes.md` D4; Assumptions.
- **What is wrong:** Existing code substitutes defaults: `weather_service.py:245,284-286` defaults missing weather code to `0`/“Clear sky”; `weather_service.py:242` defaults missing wind direction to `0`/“N” via `_format_wind_direction:160-164`. D4 changes missing weather codes to `weather_code: null` / `weather: null`, making `HourlyForecast.weather` nullable (currently required `str`, models.py:71), while Assumptions only calls out additive fields/timestamp changes. Missing `WindDirection.degrees` behavior (nullable cardinal vs “Unknown” vs “N”) is unstated.
- **Fix:** State intended missing/unknown weather and wind-direction values and record the nullable `weather`/schema change in Assumptions/decision notes.

### m4 · ADR-0002 provider-failure contract changed for alerts without recording the conflict
- **Where:** `plan.md` D7; `notes.md` D7; `docs/adrs/0002-typed-tool-outputs-and-structured-errors.md:20-24,29-30`.
- **What is wrong:** ADR-0002 says provider failures raise fixed safe `ToolError`s with `from None`; D7 instead makes alert provider timeouts/HTTP/network/malformed responses return typed `WeatherAlertsResponse` `status: unavailable` and `alerts: null`. The plan does not note this departure under Open questions or propose superseding/updating the ADR.
- **Fix:** Record the exception in the plan/decision log or add a superseding ADR note for the alert availability contract.

### m5 · R7 “`unavailable` or typed failure” ambiguous vs R5/D7
- **Where:** `plan.md` R7; R5; D7.
- **What is wrong:** R7 says malformed coverage/alerts yield “`unavailable` or typed failure without all-clear”, while R5/D7 require the single contract `status: unavailable`, `alerts: null`. “or typed failure” could be implemented as a raised `ToolError`, making the scenario non-testable as written.
- **Fix:** Make R7 say explicitly `status: unavailable` and `alerts: null`.

### m6 · Phase 1 task 1.5 names a non-existent “README.md doc-scan list”
- **Where:** `phases/01-shared-hourly.md` task 1.5.
- **What is wrong:** Verification says “README.md doc-scan list includes the updated instructions”; `README.md` has no doc-scan list. The existing scan list is `LAUNCH_DOCS` in `tests/test_docs.py:6-15`, and README only has a project-structure listing.
- **Fix:** Point to `tests/test_docs.py` `LAUNCH_DOCS` and separately name the README structure section if also updated.

### m7 · Outbound HTTP guard extension is only in Risks, not in a task
- **Where:** `plan.md` Risk; `phases/03-alerts.md` task 3.2 verification.
- **What is wrong:** `tests/conftest.py` patches only `mcp_weather.weather_service`, `mcp_weather.geocoding_service`, and `mcp_weather.features.geocoding.tool`; `tests/test_outbound_guard.py:7-14` hardcodes the same. No phase task says to add the alert service/tool module to those lists; only Risks mentions extending the guard. New alert tests could accidentally create a real `ClientSession`.
- **Fix:** Add alert module(s) to `tests/conftest.py` and `tests/test_outbound_guard.py` as task 3.2 requirement, with guard self-test.

### m8 · R1 “short arrays yield nulls” versus “malformed core data fails” undefined against existing behavior
- **Where:** `plan.md` R1; notes D1; `mcp_weather/weather_service.py:261-293`; `tests/test_weather_service.py:83-84`.
- **What is wrong:** Existing code treats missing `time` key as empty forecast (`_build_hourly_forecast({}) == []` asserted by test), whereas new “malformed core data fails” could require `internal_error`. The plan doesn’t specify which arrays/structure are core versus short value arrays.
- **Fix:** Specify core arrays/structure (missing/non-list `hourly.time` or `current`) and update old empty-forecast test expectation accordingly.

### m9 · R5 alert location/geocoding error behavior and outage isolation lack named verification
- **Where:** `plan.md` R5/D7; `phases/03-alerts.md` task 3.3.
- **What is wrong:** Existing invalid-location contract tests cover only hourly and geocode (`tests/test_contract.py:160-163`); task 3.3 verification omits tests for alert invalid location/geocoding `ToolError` and for an alert outage leaving forecast working. A broad exception catch could map geocoding failure to `unavailable` and still pass listed tests.
- **Fix:** Add contract tests for both existing tool_error cases on `get_weather_alerts` and for alert outage while forecast succeeds.

### m10 · Phase 4.4 “contract/failure/scope” review conflicts with project `small` profile
- **Where:** `phases/04-docs-release.md` task 4.4; `docs/reviews/README.md:8-18`.
- **What is wrong:** Profile says implementation review is contract lens only; extra lenses require explicit owner request/waiver.
- **Fix:** Align with contract-lens-only profile or record explicit owner request/waiver for extra lenses.

### m11 · Phase `delivers` lists claim requirements completed only in later phases
- **Where:** phase frontmatter `delivers` in all phases.
- **What is wrong:** Phase 1 lists R2/R8 but daily half/alert fields arrive later; phase 2 also lists R2/R8; phase 3 lists R9 even though docs/version/live verification are phase 4. Gate treating `delivers` as complete per phase would approve partly unmet requirements.
- **Fix:** Clarify `delivers` means advanced by phase or list only fully completed requirements and mark partial ones in task text.

### m12 · Alert/provider tests do not specify raw upstream log redaction or correlated log records
- **Where:** `plan.md` R8/D5, Risk; phase verifications.
- **What is wrong:** Same as M1; task 1.3 mentions provider error classification and task 3.2 mentions no raw upstream text only in prose; no verification names a `caplog` assertion for forecast or alert providers. Risk promises redaction tests but no task creates them.
- **Fix:** Add explicit redaction/correlation assertions and include in phase verify lines.

## Nits

- `plan.md` Summary: “The catalog stays four tools” is false for current codebase; currently two tools (`mcp_weather/server.py:96-98`, `tests/test_contract.py:100`) and becomes four.
- `notes.md` D1: lists daily `precipitation_hours` selected but D4 DailyForecast inventory and R3 omit it; add or drop to avoid requesting/dropping unused variable.
- `mcp_weather/features/geocoding/instructions.md:15-20`: geocoding instructions don’t mention new `request_id`; no task updates after phase 1 task 1.4 adds it.
- `notes.md` D7: “then matching `id`/provider order” ambiguous on tie-break; state exact deterministic tie-break.
- `phases/04-docs-release.md` task 4.3: verification only “observed results/limitations”; manual-check format requires result, machine, versions, who ran it, exact commands (`docs/demos/README.md:5-12`).
- `phases/02-daily.md` task 2.2 and `phases/03-alerts.md` task 3.2: mention `retrieved_at` but do not explicitly wire injected UTC clock from phase 1 task 1.1 into daily/alert services, so frozen-clock tests may be omitted.
- `notes.md` D4: alert field mapping uses semantic names without exact NWS JSON/model names (`areaDesc`, `instruction`, `senderName`, `web`, `id`, `messageType`).
