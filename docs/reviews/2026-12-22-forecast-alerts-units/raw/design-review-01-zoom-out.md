# Review report

No Blockers found.

## Major

### M1 · Dynamic-mode requirement and verification contradict the kit's discovery behavior
- **Where:** `plan.md` R9; `phases/03-alerts.md` task 3.3.
- **What is wrong:** R9 requires both eager and dynamic modes to list exactly `geocode_location`, `get_hourly_weather`, `get_daily_weather`, and `get_weather_alerts`, and task 3.3 requires eager/dynamic contract tests to list four tools. In dynamic mode the kit exposes `search_tools`, `call_tool`, and `get_instructions` instead of the service tools before discovery. The implementer must either break dynamic discovery/ADR-0001 or write a failing test.
- **Evidence:** `plan.md:135-136`: “Given eager and dynamic modes, when listing tools, then the catalog exposes exactly …”; `phases/03-alerts.md:40-41`: “eager/dynamic contract tests list four tools”; `tests/test_contract.py:143` asserts `"get_hourly_weather" not in names` in dynamic mode; `mcp_service_kit/discovery.py:27-31` defines `SEARCH_TOOL_NAME`, `CALL_TOOL_NAME`, and `INSTRUCTIONS_TOOL_NAME`.
- **Fix:** State the eager assertion as exactly four tools and the dynamic assertion as the discovery interface exposing/calling all four through `call_tool`, with `search_tools` finding each and eager remaining the default.

### M2 · Existing raw upstream logging is not removed and log redaction/correlation is not verified
- **Where:** `plan.md` R8, D5, Risks; `phases/01-shared-hourly.md` tasks 1.3–1.4; `phases/03-alerts.md` task 3.2.
- **What is wrong:** R8 promises “no secret/raw upstream text leaks” and D5 promises log helpers include `request_id` and “never include raw upstream bodies or secrets,” but no task changes the existing provider logs or requires tests for log redaction or correlation. Existing providers log raw upstream response bodies on non-200 responses, and existing tool/service logs do not carry `request_id`. Wire-error tests assert only exception messages, not `caplog`.
- **Evidence:** `weather_service.py:204-209` logs `extra={"response": text[:200]}`; `geocoding_service.py:229-232` does the same; `weather_service.py:317`, `geocoding_service.py:184-186`, and `features/hourly_weather/tool.py:34-39` log without a request ID; `tests/test_provider_errors.py:58-66` only asserts the `ToolError` message omits the sentinel body. `plan.md:216` promises “redaction tests” but no phase task creates them.
- **Smallest check:** Return a non-200 fake response containing a sentinel body, call each provider/tool, and assert the sentinel is absent from `caplog.text` and that log records carry the `request_id` returned in the response. Also assert two calls produce different IDs and that dynamic-mode inner tool logs reuse the outer proxy ID.

### M3 · Alert invalid-location/geocoding error behavior and forecast isolation are unverified
- **Where:** `plan.md` R5; `phases/03-alerts.md` task 3.3.
- **What is wrong:** R5 requires invalid-location and geocoding failures on `get_weather_alerts` to keep the existing structured `tool_error`, and requires alert outages not to affect forecast tools. Task 3.3 says to preserve this, but its verification names only output schema, status states, and request ID. Existing contract tests do not include `get_weather_alerts`. A broad exception handler around geocoding in the new tool/service could map `ToolError("Location not found")` or `ToolError("Geocoding service unavailable")` to `status: unavailable` and still pass the listed verifications.
- **Evidence:** `plan.md:108`: “Given invalid location or geocoding failure, when called, then existing structured `tool_error` remains”; `phases/03-alerts.md:38-41`; `tests/test_contract.py:160-175` parametrizes invalid locations only over `get_hourly_weather` and `geocode_location`; `tests/test_contract.py:177-190` tests geocoder miss only for `geocode_location`.
- **Smallest check:** Add `get_weather_alerts` to the invalid-location parametrization and add contract tests asserting both `"Location not found"` and `"Geocoding service unavailable"` produce `tool_error`, plus a test where alert lookup returns `unavailable` while `get_hourly_weather` still succeeds.

### M4 · R7 permits a different alert failure contract than R5 and D7
- **Where:** `plan.md` R7; compare R5 and D7; `notes.md` D7.
- **What is wrong:** R7 says malformed coverage/alerts yield “`unavailable` or typed failure without all-clear.” R5 and D7 require specifically a typed `WeatherAlertsResponse` with `status: unavailable` and `alerts: null`. “Or typed failure” could justify raising a `ToolError`, removing the explicit unavailable status and making the availability contract unverifiable as written.
- **Evidence:** `plan.md:122`: “status is `unavailable` or typed failure without all-clear”; `plan.md:107` requires `status` `unavailable` and `alerts` `null`; `notes.md:160-162` requires the typed response.
- **Fix:** Make R7 say explicitly `status: unavailable` and `alerts: null`.

## Minor

### m1 · `country_code` is added to `LocationData` without a task to populate or validate it
- **Where:** `plan.md` D3/Assumptions; `notes.md` D3/D4; `phases/01-shared-hourly.md` task 1.1; `geocoding_service.py:376-382`; `location_data.py:29-39,42-70`.
- **What is wrong:** The plan adds optional `country_code` to `LocationData` and says `auto` resolves via it, but no task updates `GeocodingService.geocode_location()` to copy provider `country_code`, updates `LocationInfo` to validate it, or tests `to_dict`/`from_dict` round-trips and malformed values. In practice `auto` will rely only on the country-name fallback, and a malformed cached `country_code` could bypass the validation path required by `docs/decision-log.md:7`.
- **Fix:** Task the provider mapping, `LocationInfo` validation, cache round-trip, and malformed-value handling.

### m2 · D4 omits current `uv_index`, which R4 and the probe list require
- **Where:** `plan.md` R4; `notes.md` D1/D4/D6; `phases/01-shared-hourly.md` task 1.2.
- **What is wrong:** R4 says current and hourly records include UV index, and the notes list current `uv_index` among requested/mapped variables, but D4's explicit `CurrentConditions` additions omit `uv_index` (`notes.md:109-110`). A reader following the model inventory can omit current UV index while matching the listed tasks.
- **Fix:** Add `uv_index` to `CurrentConditions` in D4 and include it in phase 1 model/enrichment tests.

### m3 · Missing-value semantics change existing `weather`/wind contracts without being recorded as a schema change
- **Where:** `plan.md` R4 and Assumptions; `notes.md` D4; `weather_service.py:242-286`; `mcp_weather/features/hourly_weather/models.py:41,71`.
- **What is wrong:** R4 says to preserve existing “null/missing semantics,” but D4 changes missing weather code from the current default `"Clear sky"` to nullable `weather_code: null` / `weather: null`. That makes `weather` nullable in output models, which is a schema contract change, not merely an additive field, and the handling of missing wind direction (currently defaults to `0`/“N”) is unstated. Assumptions mention only additive fields and timestamp strings.
- **Fix:** State the nullable `weather` and wind-direction behavior explicitly in Assumptions/decision notes and update the affected models/tests deliberately.

### m4 · ADR-0002 departure for alert provider failures is not recorded
- **Where:** `plan.md` D7 and Links; `notes.md` D7; `docs/adrs/0002-typed-tool-outputs-and-structured-errors.md:20-30`; `docs/decision-log.md`.
- **What is wrong:** ADR-0002 requires provider failures to raise fixed safe `ToolError`s with `from None`; D7 makes alert provider timeouts/HTTP/malformed responses return a typed `WeatherAlertsResponse` with `status: unavailable`. The plan treats this as an extension without a superseding ADR note or a decision-log entry.
- **Fix:** Record the exception in the plan decision log or propose an ADR update before implementation.

### m5 · “Short arrays” versus “malformed core data” is undefined and conflicts with an existing test
- **Where:** `plan.md` R1; `notes.md` D1; `weather_service.py:261-293`; `tests/test_weather_service.py:83-84`.
- **What is wrong:** R1 requires malformed core data to fail while short value arrays yield nulls, but the plan does not define which structures are core. Existing behavior returns an empty forecast when `hourly.time` is missing (`test_build_hourly_forecast_returns_empty_without_times` asserts `[]`). An implementer can keep old behavior or fail the old test without a plan decision.
- **Fix:** Define core structures (for example missing/non-list `hourly.time` or `current`) and state how the existing empty-forecast test changes.

### m6 · Extending the outbound HTTP guard is only promised under Risks, not assigned to a task
- **Where:** `plan.md` Risks; `phases/03-alerts.md` task 3.2; `tests/conftest.py:34-42`; `tests/test_outbound_guard.py:7-14`.
- **What is wrong:** The autouse guard patches only `weather_service`, `geocoding_service`, and `features.geocoding.tool`. The alert service/tool module is not added, and no phase task requires updating `conftest.py` or the guard self-test. New alert tests could instantiate a real `ClientSession` and reach the network.
- **Fix:** Add the alert service/tool binding to the guard lists and a guard self-test as part of task 3.2.

### m7 · `coverage.supported` semantics are undefined for an unavailable `/points` lookup
- **Where:** `notes.md` D4 and D2; `plan.md` R5.
- **What is wrong:** `WeatherAlertsResponse` requires `coverage` with a `supported` field and no nullability/optionality is specified. When `/points` times out or returns malformed data, support is unknown, yet the response must still carry `coverage`. A reader can set `supported: false`, which implies unsupported geography, or fail schema construction.
- **Fix:** Define whether `coverage` or `supported` is nullable/unavailable for `status: unavailable`, or define the exact coverage values for that state.

### m8 · Phase 4.4 review lenses conflict with the project review profile
- **Where:** `phases/04-docs-release.md` task 4.4; `docs/reviews/README.md:8-18`.
- **What is wrong:** Task 4.4 requests a “contract/failure/scope” implementation review, while the `small` profile specifies implementation review is contract-lens only unless the owner requests extra lenses and records a waiver.
- **Fix:** Align the task with contract-lens-only review or record the owner waiver.

### m9 · Phase `delivers` metadata overstates what each phase completes
- **Where:** `phases/01-shared-hourly.md` through `phases/04-docs-release.md` frontmatter.
- **What is wrong:** Phase 1 and Phase 2 claim `delivers: [R2, R8]` when only parts of those requirements are complete (daily/alert halves arrive later); Phase 3 claims R9 while docs, version, and live verification arrive in Phase 4. A gate treating `delivers` as completed requirements could approve an incomplete phase.
- **Fix:** Mark partial advancement explicitly or list only requirements fully completed by the phase.

### m10 · Phase 1 verification points to a nonexistent README doc-scan list
- **Where:** `phases/01-shared-hourly.md` task 1.5; `tests/test_docs.py:6-15`.
- **What is wrong:** Verification says “`README.md` doc-scan list includes the updated instructions”; `README.md` has no doc-scan list. The actual list is `LAUNCH_DOCS` in `tests/test_docs.py`.
- **Fix:** Point to `tests/test_docs.py` and name the new instruction files to add.

### m11 · `current_age_seconds` null/future behavior has no named verification
- **Where:** `plan.md` R8; `phases/01-shared-hourly.md` task 1.3.
- **What is wrong:** R8 requires unknown/future current age to be null. Task 1.3 prose restates it, but the verification list does not name a test, and existing tests contain no `current_age_seconds` coverage. A plausible failure is returning a negative age for a future provider timestamp or raising on missing `current.time`.
- **Smallest check:** Add service tests with a missing `current.time` and with a future current epoch, asserting `current_age_seconds` is null.

### m12 · Unit-metadata mismatch guarantee has no named test
- **Where:** `plan.md` R2; `notes.md` D3; `phases/01-shared-hourly.md` task 1.3; `phases/02-daily.md` task 2.2.
- **What is wrong:** R2 requires a provider unit-metadata mismatch to fail safely rather than relabel values. Task text says to validate metadata, but the verification lines do not name a mismatch test, and existing provider tests only exercise happy-path field mapping and malformed payloads. A response requesting imperial but returning metric metadata could be relabeled and still pass.
- **Smallest check:** Add a fake provider fixture whose `*_units` metadata disagrees with the requested unit system and assert it produces the malformed-provider `internal_error` path without relabeling.

## Nits

- `plan.md` Summary: “The catalog stays four tools” is inaccurate—the current catalog has two tools (`mcp_weather/server.py:97-98`, `tests/test_contract.py:100`); say it becomes four.
- `notes.md` D1: daily `precipitation_hours` is listed as selected but absent from R3/D4; drop it or model it.
- `notes.md` D7: “matching `id`/provider order” is ambiguous as a tie-break and does not state how `None` severity/urgency sorts.
- `mcp_weather/features/geocoding/instructions.md`: no task updates it for the new `request_id` field added in phase 1 task 1.4.
- `notes.md` D4: alert fields use semantic names rather than exact NWS JSON keys (`areaDesc`, `instruction`, `senderName`, `web`, `messageType`); specify the mapping.
- `docs/demos/README.md:5-12`: the manual-check template requires Result and Who ran it, but phase 4 task 4.3 and notes D9 name only machine/versions/commands/observations.
- `docs/adrs/0001-eager-tool-discovery-default.md`: its title/context still describes a two-tool catalog; note or update it when the catalog becomes four tools.
- `plan.md` R9/Risks: the output-size comparison has no pass/fail threshold and covers only hourly `hours=12`, not the potentially large alert payloads.