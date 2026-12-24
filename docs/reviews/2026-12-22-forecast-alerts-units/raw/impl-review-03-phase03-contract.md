# Phase 03 contract review

**Diff reviewed:** `16e75d257153ed2c75037054027a4ff2e50cb248..b3d9b2024600c6fedfe2055be1bdad3c6c399e03`  
**Verdict:** No blocker or major functional defect found. R5–R8 are implemented in the expected places and reuse the shared geocoding/correlation/http/time helpers. Findings are primarily verification gaps where a regression could pass the current suite, plus a few nits.

## 1. Promise → enforcement → test map

| Promise | Enforcing code | Test that protects it |
| --- | --- | --- |
| R5 location validation before provider work | `mcp_weather/features/weather_alerts/tool.py:36-45`; `mcp_weather/weather_alerts_service.py:284-287` | `tests/test_contract.py:474-491`; `tests/test_weather_alerts_service.py:789-795` (see F5) |
| R5 geocode first, fresh cache bypass, existing `ToolError` behavior | `mcp_weather/weather_alerts_service.py:291-293`; `mcp_weather/geocoding_service.py:450-489` | `tests/test_weather_alerts_service.py:745-786` |
| R5 success / empty success, `request_id`, coverage true | `mcp_weather/weather_alerts_service.py:313-358`; `mcp_weather/features/weather_alerts/models.py:102-116` | `tests/test_weather_alerts_service.py:261-402`; `tests/test_contract.py:344-394` |
| R5 supported `/points` + `/alerts/active` failure → `unavailable`, `alerts: null`, supported true | `mcp_weather/weather_alerts_service.py:327-358,399-421` | `tests/test_weather_alerts_service.py:569-629` |
| R5 `/points` failure → `unavailable`, supported null | `mcp_weather/weather_alerts_service.py:360-398,399-421` | `tests/test_weather_alerts_service.py:532-566` |
| R5 valid `InvalidPoint` → `unsupported`, supported false, nullable timezone | `mcp_weather/weather_alerts_service.py:73-89,360-369` | `tests/test_weather_alerts_service.py:441-529` |
| R5 forecast responses carry no alert claim; instructions forbid all-clear from forecasts | Existing forecast models; `mcp_weather/features/hourly_weather/instructions.md:68-73`; `daily_weather/instructions.md:70-75`; `server.py:156-165` | `tests/test_contract.py:269-343` exact output keys; `tests/test_docs.py:86-110,144-163` |
| R6 field preservation, no truncation, geometry ignored | `mcp_weather/weather_alerts_service.py:153-202`; `models.py:52-73` | `tests/test_weather_alerts_service.py:261-366` (see F3); `tests/test_contract.py:372-392` |
| R6 future-onset watch, `ends` distinct from `expires` | `mcp_weather/weather_alerts_service.py:169-178` | `tests/test_weather_alerts_service.py:283-291,362-364` |
| R6 sort key `(sev_key, urg_key, id.casefold, provider_index)` | `mcp_weather/weather_alerts_service.py:44-55,130-150,201` | `tests/test_weather_alerts_service.py:405-438` (see F4, F7) |
| R6 alert `id` precedence and `source_id`/`source_url` preservation | `mcp_weather/weather_alerts_service.py:154-161,179-181` | `tests/test_weather_alerts_service.py:345-364` (see F2) |
| R6 2 MiB alert cap, oversize → unavailable, retain every alert under cap | `mcp_weather/shared/http_utils.py:8,16-53`; `service.py:245,328` | `tests/test_weather_alerts_service.py:696-720`; `tests/test_provider_errors.py:407-423` |
| R7 both endpoints share headers, 10s/5s timeouts, URL shapes | `mcp_weather/weather_alerts_service.py:220-246,304-334` | `tests/test_weather_alerts_service.py:670-694` |
| R7 one overall 15s deadline | `mcp_weather/weather_alerts_service.py:309-334` | `tests/test_weather_alerts_service.py:723-742` (see F1) |
| R7 `/points` 200 Feature + object `properties`; optional metadata tolerated | `mcp_weather/weather_alerts_service.py:92-110,313-326` | `tests/test_weather_alerts_service.py:369-402,642-667`; failures `532-566` |
| R7 no country-name check, no forecast-zone-only query or derived alerts | `mcp_weather/weather_alerts_service.py:304-334` | Asserted by service implementation paths; `532-566` international-style failures |
| R8 UTC `retrieved_at`, provenance, fixed scope | `mcp_weather/weather_alerts_service.py:257-271`; `models.py:13-17,26-73,102-116` | `tests/test_weather_alerts_service.py:325-338,465-478`; `tests/test_contract.py:971-999` (see F6) |
| R8 `request_id` in all typed alert results; error envelopes omit it | `mcp_weather/weather_alerts_service.py:248-277,289`; `tool.py:47-61` | `tests/test_weather_alerts_service.py:323-338,463-477,550-612,745-771`; `tests/test_contract.py:590-609,1002-1024,1051-1098` |
| R8 correlated, sanitized logs incl. extras and sentinel exceptions | `mcp_weather/weather_alerts_service.py:272-276,290,336-341,370-375,385-390,400-405`; `tool.py:39-70` | `tests/test_weather_alerts_service.py:834-863`; `tests/test_contract.py:771-809,1051-1098` |
| Task 3.1 NWS config/defaults/env | `mcp_weather/config.py:16-22,66-77` | `tests/test_config.py:55-81` |
| Task 3.2 ADR-0002 decision-log qualification | `docs/decision-log.md:7` | Review-only; row names both earlier provider rows |
| Task 3.3 four tools, eager/dynamic, isolation, geocode errors | `mcp_weather/server.py:55,61-63,96-114`; `tool.py:30-71` | `tests/test_contract.py:269-471,560-695,971-1098`; `tests/test_server.py:69-83`; `tests/test_weather_alerts_service.py:874-921` |
| Task 3.4 instructions, `service_description`, READMEs/compose refs | `server.py:140-166`; `weather_alerts/instructions.md`; `mcp_weather/{,features/,shared/}README.md`; `compose.yaml` | `tests/test_docs.py:113-183` (see F12) |
| Outbound guard covers new module bindings | `tests/conftest.py:34-46` | `tests/test_outbound_guard.py:9-53` |

## 2. Universal claims checked

- **"No cache read/write" for alerts' fresh geocoding**: only `get_location_coordinates(..., use_cache=False)` at `weather_alerts_service.py:291-293`; both cache branches in `geocoding_service.py:466-489` are gated by `use_cache`. No other cache access exists in the new service. Covered by `tests/test_weather_alerts_service.py:745-771`.
- **"No NWS call before validation/geocoding success"**: tool validation at `tool.py:36-45`; service validation `service.py:284-287`; geocoding `291-293`; the NWS `try` starts at `308`. No NWS call occurs on geocoding failure (tested at `778-786`). The *ordering between validation and geocoding* is not observed (F5).
- **"All typed alert results (`success`/`unavailable`/`unsupported`) carry `request_id`"**: every return flows through `_build_response` (`service.py:248-277`), with six return sites (`342,351,362,376,391,414`). No direct `WeatherAlertsResponse` construction bypasses it. Tests cover all three statuses.
- **"Never cache alerts" / up to two NWS requests**: `service.py:310-334` calls `_nws_json` at most twice with no retry or cache; geocoding is called once at `291`. Tests: `745-771`, `798-831`.
- **"Never false empty success"**: `_parse_alerts` is only reached after status 200 and raises for malformed shape (`service.py:185-202`); every failure path builds `alerts=None`. Tests: `532-629`.
- **"Every provider alert retained without truncation" under 2 MiB**: `_parse_alerts` maps all features and sorts (`service.py:185-202`); `read_provider_json` caps reads at 2 MiB (`http_utils.py:8-28`). Tests: near/over cap `696-720`, long text `264-291,357-358`, multi-alert `405-438`.
- **"All other 400/404 bodies are unavailable"**: `_is_valid_invalid_point` (`service.py:73-89`) requires 400/404, exact media type ignoring parameters, exact `type`, integer matching `status`; otherwise `360-383` returns unavailable. Tests: `481-529`.
- **"Logs never contain raw bodies/secret/unfiltered exception text" (all new log calls)**: every new service log is `correlation_log` with fixed text plus `status` or `error_type` only (`272-276,290,336-341,370-375,385-390,400-405`); tool logs use `error_type` and location only (`tool.py:39-70`). No body or `{e}` interpolation. Tests: `834-863`.
- **"Every result carries resolved timezone precedence"**: applied at `service.py:294-299,318-320,348,357,368,382,397,413`. Tests cover success and unsupported/points failures; alerts-failure path with differing point/location timezones is not distinguished (F11).
- **"Every alert mapped once, no geometry"**: single mapping at `service.py:153-182`; no geometry field in `WeatherAlert`; tested at `tests/test_weather_alerts_service.py:365-366`.

## 3. Findings

### F1 — Minor: overall 15s deadline is not observed as one shared budget across both NWS requests
- **Location:** `tests/test_weather_alerts_service.py:723-742`; enforcement `mcp_weather/weather_alerts_service.py:309-334`
- **Requirement:** R7, D2, D8 ("one overall 15s deadline")
- **Failure scenario:** A refactor wraps each `_nws_json` call in its own `asyncio.timeout(15)` instead of one enclosing timeout. With `/points` taking 9s and `/alerts/active` taking 9s (each under the 10s per-request timeout), a call returns `success` after ~18s instead of `unavailable` at 15s. Both existing timeout tests use one delayed response of 0.2s against a 0.05s limit, so they pass under either design.
- **Evidence:** `service.py:309` correctly wraps both awaits; `test_nws_overall_deadline_returns_unavailable` only delays one response per call (`723-742`).
- **How to expose:** Monkeypatch `NWS_OVERALL_DEADLINE_SECONDS` to ~0.05; make points delay 0.03s and alerts delay 0.03s (total 0.06s, each under limit); assert `unavailable` with `coverage.supported is True`. A per-request implementation would wrongly succeed.

### F2 — Minor: alert `id` and `source_id` precedence when both candidates exist is untested
- **Location:** `tests/test_weather_alerts_service.py:261-366`; code `mcp_weather/weather_alerts_service.py:154-161`
- **Requirement:** R6, D2 (`id` ← `properties.id` else `feature.id`; `source_id` ← `@id` else feature id)
- **Failure scenario:** Swapping either precedence (`feature_id or properties_id`, or choosing `feature_id` over `@id`) leaves every existing test passing: the first fixture has `properties.id` but no `feature.id`; the second has `feature.id` but no `properties.id`; no fixture sets both `properties.id`/`feature.id` or both `@id`/`feature.id`. Responses would then expose a different alert identity/source identifier.
- **Evidence:** Fixtures at `tests/test_weather_alerts_service.py:270-313`; assertions `347-356`.
- **How to expose:** Add a fixture with `properties.id="p"`, `feature.id="f"`, `@id="urn:p"`, and assert `alert.id == "p"` and `alert.source_id == "urn:p"`.

### F3 — Minor: mapped values for `certainty`, `headline`, `status`, `sent`, and `effective` are never asserted
- **Location:** `tests/test_weather_alerts_service.py:261-366,405-438`; code `mcp_weather/weather_alerts_service.py:162-182`
- **Requirement:** R6 (preserve official fields), R8 (distinct alert time semantics)
- **Failure scenario:** A typo in `_map_alert`, e.g. reading `"headlin"`, `"certaintyName"`, or `"sentTime"`, produces `None` silently. The fixture supplies those values, but no test asserts the mapped results; `test_contract.py:372-392` only checks key presence/types, and `sample_alert` constructs the model directly. The response would silently drop official headline/certainty/status/timestamps while all tests pass.
- **Evidence:** Fixture values at `tests/test_weather_alerts_service.py:79-87,276-307`; assertions at `325-364` cover `id`, `event`, `onset`, `ends`, `expires`, `description`, `instruction`, `area_desc`, `message_type`, `sender_name`, URLs/IDs, but not the five listed fields.
- **How to expose:** In `test_alerts_success_maps_fields_preserves_text_and_ignores_geometry`, assert `flood.headline`, `flood.certainty`, `flood.status`, `flood.sent`, and `flood.effective` equal the fixture values.

### F4 — Minor: several explicit sort-key elements are untested
- **Location:** `tests/test_weather_alerts_service.py:405-438`; code `mcp_weather/weather_alerts_service.py:44-55,130-150`
- **Requirement:** R6 sort key `(sev_key, urg_key, id_casefold, provider_index)`
- **Failure scenario:** All fixture ids are lowercase, so changing `alert.id.casefold()` to `alert.id` passes. `Moderate`, `Expected`, and the literal `"Unknown"` value appear nowhere in the test, so misspelling or dropping those rank-table entries passes. Mixed-case IDs, or `"Moderate"`/`"Expected"`/`"Unknown"` alerts, would be ordered incorrectly without a test failure.
- **Evidence:** Sort fixture ids at `405-415` (`z`, `a`, `unknown-sev`, `empty-sev`, `special`, `dup`, `extreme`); rank tables `service.py:44-55`; normalization `130-138`.
- **How to expose:** Add alerts with ids `"B"` and `"a"` at equal severity/urgency, plus severities `"Moderate"` and `"Unknown"` and urgency `"Expected"`, and assert the resulting order.

### F5 — Minor: invalid-location ordering before geocoding is not observed
- **Location:** `tests/test_weather_alerts_service.py:789-795`; code `mcp_weather/weather_alerts_service.py:284-293`
- **Requirement:** R5, D7 ("before any provider/NWS call")
- **Failure scenario:** If service validation were moved after the geocoding call, this test still passes because `make_service()` uses an internal `geocode_calls` list that is discarded when not passed (`223-249`), and the fake geocoder succeeds before validation would raise. In production, invalid input during a geocoding outage would first issue an unnecessary provider request and return `Geocoding service unavailable` instead of `Invalid location`.
- **Evidence:** `test_invalid_location_makes_no_geocoding_or_nws_requests` only asserts `session.calls == []` (NWS fake); no assertion on geocoding calls. `make_service` accepts `geocode_calls` at `228` but the test does not supply it.
- **How to expose:** Pass `geocode_calls=[]` into `make_service` and assert it remains empty after the invalid-location loop.

### F6 — Nit: fixed coverage `scope` literal is not pinned by any test
- **Location:** `tests/test_contract.py:971-999`; `mcp_weather/features/weather_alerts/models.py:14-17,30`
- **Requirement:** Terms "Coverage" / R8 fixed `scope`
- **Failure scenario:** `test_contract.py:982` asserts `coverage.scope == ALERT_COVERAGE_SCOPE`, comparing the constant to itself. Editing `ALERT_COVERAGE_SCOPE` to different wording passes every model/service test; `test_docs.py:125-126` only checks a substring in the instructions, not the response constant. The public `coverage.scope` string could drift from the contract unnoticed.
- **Evidence:** Constant definition `models.py:14-17`; test compares to imported constant at `test_contract.py:982`; `test_docs.py:113-141` checks instructions only.
- **How to expose:** Assert the exact contract string (`"US National Weather Service active alerts by point (county and forecast zones); not exhaustive of all official products"`) in `test_contract.py`, or check `models.ALERT_COVERAGE_SCOPE == <literal>`.

### F7 — Nit: `_classification_key` strips whitespace, deviating from the exact R6 key definition
- **Location:** `mcp_weather/weather_alerts_service.py:130-138`
- **Requirement:** R6 (`casefold`, `"unknown"` casefold; otherwise `(5, casefold)`)
- **Failure scenario:** Severity `" Severe "` is classified as known Severe `(1, "")` instead of `(5, " severe ")`; `" UNKNOWN "` is classified as `(4, "")` instead of `(5, " unknown ")`. Provider values are normally trimmed, so this is an edge-case deviation from the exact stated key.
- **Evidence:** `normalized = value.strip().casefold()` at `service.py:133`; contract defines the key from `casefold` without stripping.
- **How to expose:** Add a sort test with a padded classification or remove `.strip()` to match the written key exactly. Rate Nit because normal NWS payloads do not pad classification strings.

### F8 — Minor: duplicated test response/content fakes across three test modules
- **Location:** `tests/test_weather_alerts_service.py:119-147` vs `tests/test_provider_errors.py:19-31` and `tests/test_weather_service.py:31-44`
- **Requirement:** Task 3.2 verification / maintainability
- **Failure scenario:** The new `FakeContent` ignores its `n` argument (`tests/test_weather_alerts_service.py:123-126`), while `test_provider_errors.FakeContent` honors `n`/`chunk_size` (`19-31`). A future fix to chunked-read test behavior applied to one copy will not reach the others, and the alert tests exercise a different stream behavior than the shared reader tests. `FailingContent` is also redefined locally at `test_provider_errors.py:320,361,427` and in the new file at `129-134`.
- **Evidence:** Three near-identical `FakeContent` classes; two FakeResponse/FakeSession families.
- **How to expose:** Move a common fake stream/response helper into `tests/conftest.py` (or a shared test module) and reuse it from all three files; keep only NWS-specific response/session wrappers in the new test file.

### F9 — Nit: alert instruction doc test duplicates `tests/test_docs.py`
- **Location:** `tests/test_weather_alerts_service.py:924-948` vs `tests/test_docs.py:113-141`
- **Requirement:** Excess / maintainability
- **Failure scenario:** Both load the same `instructions.md` and assert an overlapping term list (`get_weather_alerts`, status terms, `coverage`, `fixed scope`, `ends`, `expires`, `onset`, `request_id`, timeout/cap strings). A wording change must update both, and only one unique term (`must not be used to claim "no alerts"`) is added by the duplicate.
- **Evidence:** Overlapping term lists at `test_weather_alerts_service.py:929-947` and `test_docs.py:117-140`.
- **How to expose:** Move the unique phrase assertion into `test_docs.py:113-141` and delete `test_alert_instruction_doc_requirements`, or keep only one doc test.

### F10 — Nit: `_default_nws_user_agent` duplicates the package-version fallback already in `mcp_weather/__init__.py`
- **Location:** `mcp_weather/config.py:16-22` vs `mcp_weather/__init__.py:18-23`
- **Requirement:** D8 ("existing `importlib.metadata.version`/`PackageNotFoundError` fallback pattern")
- **Failure scenario:** If the package-version lookup or fallback changes in `mcp_weather/__init__.py`, the NWS default User-Agent keeps its own copy and can drift from `service_version`/`__version__`.
- **Evidence:** Both implement the same try/except and `"0.0.0"` fallback; `config.py` imports `version` separately.
- **How to expose:** Reuse `__version__` from the package (careful with import order) or move the fallback into one shared helper and test that both values agree.

### F11 — Nit: timezone precedence on the alerts-failure path is not distinguished from location fallback
- **Location:** `tests/test_weather_alerts_service.py:569-612`; code `mcp_weather/weather_alerts_service.py:413`
- **Requirement:** Terms "Coverage" timezone precedence; R5
- **Failure scenario:** The failure test uses a location whose timezone (`America/New_York`, `make_location`) equals the `/points` `timeZone` default (`America/New_York`). If the exception handler used `fallback_timezone` instead of `resolved_timezone` (`service.py:413`), a response with a valid point `timeZone` and legacy `"auto"` location timezone would return `timezone: null` after an alerts failure, and the existing tests would still pass.
- **Evidence:** `test_alerts_endpoint_failures_return_unavailable_with_supported_true` uses defaults at `31-37,48-64`; only success/unsupported tests vary the two timezones (`632-667`).
- **How to expose:** Add a case with `geocode_result=make_location(timezone="auto")`, `points_feature(time_zone="America/Chicago")`, and an alerts 500; assert `timezone == "America/Chicago"`.

### F12 — Nit: doc tests do not pin the required warnings/safety/briefing guidance wording in hourly/daily/server instructions
- **Location:** `tests/test_docs.py:144-163`; docs `hourly_weather/instructions.md:68-73`, `daily_weather/instructions.md:70-75`, `server.py:156-165`
- **Requirement:** Task 3.4 / R9 instruction wording ("for warnings/severe-weather/safety/briefings")
- **Failure scenario:** Removing the "Consult get_weather_alerts for warnings... safety... briefings" sentence while retaining `get_weather_alerts`, status words, and `"no alerts"` still passes `test_alert_guidance_in_forecast_and_server_instructions`; the service description only requires `"warnings"` or `"safety"`. Agents would lose the critical instruction to use alerts for safety briefings without a failing test.
- **Evidence:** Assertions at `tests/test_docs.py:155-163` check only tool name, status terms, `"no alerts"`, and one of `"warnings"`/`"safety"` in the description.
- **How to expose:** Add assertions for `"warnings"`, `"safety"`, and `"briefing"` (and `"severe"` if required) in hourly, daily, alerts, and server instructions.

### F13 — Nit: shared-geocoding-service identity is not asserted
- **Location:** `tests/test_weather_alerts_service.py:874-896`; code `mcp_weather/server.py:61-63`
- **Requirement:** Task 3.3 ("Register `get_weather_alerts` tool/service with shared geocoding service")
- **Failure scenario:** The end-to-end test checks both services are non-`None` (`883-884`) and monkeypatches `alerts_service.geocoding_service`; if `server.py:63` created a new `GeocodingService` instance for alerts, tests would still pass. Alerts would then bypass cache independently but use a separate service/config instance.
- **Evidence:** `server.py:61-63` passes `self.geocoding_service`; the test never asserts `app_service.alerts_service.geocoding_service is app_service.geocoding_service`.
- **How to expose:** Add an identity assertion in `test_alert_tool_end_to_end_uses_real_service` (or a server initialization test).

### F14 — Nit: `test_malformed_provider_maps_to_internal_error` alerts case masks real alert-provider malformed semantics
- **Location:** `tests/test_contract.py:812-833`; code `mcp_weather/weather_alerts_service.py:399-421`
- **Requirement:** R5/R7/D7 (malformed alert provider payload → typed `unavailable`)
- **Failure scenario:** The parametrized test injects `MalformedProviderPayloadError` at the fake `alerts_service.get_weather_alerts` boundary and expects `internal_error`. Real malformed NWS payloads are caught by `service.py:399-421` and become typed `unavailable`; only malformed geocoding or unexpected service bugs reach the tool as `MalformedProviderPayloadError`. The test name can mislead a reader into thinking malformed alert payloads should map to `internal_error`, and duplicates the generic unexpected-error check already covered by `test_unexpected_exception_generic_message`.
- **Evidence:** `tests/test_contract.py:812-827`; real service catch at `service.py:399-421`; service tests `532-629`.
- **How to expose:** Rename/scope the alerts case as an unexpected tool-boundary exception, or remove it from the `MalformedProviderPayloadError` parametrization and rely on the service tests plus `test_unexpected_exception_generic_message`.

## 4. Reuse & placement inventory

**Added modules / files**

- `mcp_weather/weather_alerts_service.py` — placed beside `weather_service.py`/`geocoding_service.py` per D2. Reuses `read_provider_json` (`shared/http_utils.py:31-53`), `request_context`/`correlation_log` (`shared/correlation.py:31-56`), `parse_zoneinfo`/`ensure_utc`/`format_utc`/`utc_now` (`shared/time_utils.py:10-48`), `LocationRequest`/`Coordinates` (`shared/models.py:58-129`), `GeocodingService.get_location_coordinates` (`geocoding_service.py:450-491`). No existing NWS/media-type/classification equivalent found.
- `mcp_weather/features/weather_alerts/{__init__,models,tool}.py` and `instructions.md` — follows the existing feature pattern (hourly/daily/geocoding); re-exported through `mcp_weather/models.py:20-25,38,52-54` matching compat tests.

**Added functions/classes/fields**

- Service helpers/classes: `_header_value`, `_is_media_type`, `_is_valid_invalid_point`, `_points_properties`, `_metadata_str`, `_metadata_timezone`, `_optional_alert_str`, `_non_empty_id`, `_classification_key`, `_alert_sort_key`, `_map_alert`, `_parse_alerts`, `WeatherAlertsService` (`__init__`, `_request_timeout`, `_headers`, `_nws_json`, `_build_response`, `get_weather_alerts`). All new; `_nws_json` is shared by both endpoints, `_classification_key` shared by severity and urgency.
- Models/constants: `ALERT_PROVIDER`, `ALERT_COVERAGE_SCOPE`, `AlertStatus`, `WeatherAlertsRequest`, `AlertCoverage`, `WeatherAlert`, `WeatherAlertsResponse` — all required by D4/Task 3.1; `AlertStatus` not re-exported in `mcp_weather.models`, which D4 does not require.
- Tool: `register_tool`, inner `get_weather_alerts` — duplicates the validation/error/log wrapper pattern already present in `hourly_weather/tool.py:35-73`, `daily_weather/tool.py:35-74`, `geocoding/tool.py:26-68`; consistent with the feature architecture rather than a new divergence. `WeatherAlertsRequest` is constructed in both `tool.py:36-45` and `service.py:284-287`; the service copy is needed for direct-service validation and tests.
- Config: `_default_nws_user_agent` and `nws_alerts_url`/`nws_points_url`/`nws_user_agent` in `WeatherAPIConfig:16-22,66-77`; see F10 for the duplicated version fallback.
- Tests: `tests/test_weather_alerts_service.py` adds helpers/fixtures `make_location`, `points_feature`, `alert_feature`, `alerts_collection`, `problem_payload`, `FakeContent`, `FailingContent`, `OversizeContent`, `FakeNWSResponse`, `FakeNWSSession`, `make_api_config`, `make_service`, `success_session`, constants `NOW`/`CAP_BYTES`, and tests `test_alerts_success_maps_fields_preserves_text_and_ignores_geometry`, `test_alerts_empty_success_and_optional_metadata`, `test_alert_sorting_known_unknown_case_and_ties`, `test_invalid_point_problem_details_returns_unsupported`, `test_invalid_point_requires_exact_problem_details`, `test_points_failures_return_unavailable_with_unknown_support`, `test_alerts_endpoint_failures_return_unavailable_with_supported_true`, `test_alerts_ignores_geometry_and_missing_id_is_unavailable`, `test_alert_timezone_precedence_and_invalid_optional_fields`, `test_nws_headers_timeouts_urls_and_response_cap`, `test_nws_overall_deadline_returns_unavailable`, `test_alerts_bypass_geocoding_cache_and_are_not_cached`, `test_geocoding_errors_make_no_nws_requests`, `test_invalid_location_makes_no_geocoding_or_nws_requests`, `test_upstream_request_counts`, `test_alert_logs_sanitized_and_correlated`, `test_unexpected_geocoding_error_propagates`, `test_alert_tool_end_to_end_uses_real_service`, `test_alert_instruction_doc_requirements`.
- `tests/test_contract.py` adds `sample_alert`, `sample_alerts_response`, and tests `test_alert_request_model_and_schema_exports`, `test_alert_typed_failure_statuses_are_successful_tool_results`, `test_alert_unavailable_does_not_affect_hourly_forecast`, `test_alert_request_id_and_tool_logs`, `test_dynamic_inner_alert_tool_logs_reuse_outer_request_id`, plus parameterization/assertion updates to existing four-tool tests.
- `tests/test_config.py` adds `test_nws_config_defaults_and_env_overrides`, `test_nws_user_agent_falls_back_without_package_metadata`.
- `tests/test_docs.py` adds `test_alert_instructions_document_status_coverage_and_limits`, `test_alert_guidance_in_forecast_and_server_instructions`, `test_module_readmes_and_compose_reference_all_features` (see F9/F12).
- `tests/conftest.py` adds `OUTBOUND_GUARD_TARGETS`; `tests/test_outbound_guard.py` adds `test_outbound_guard_covers_every_client_session_binding`; AST check covers current `from aiohttp import ClientSession` bindings only (not `import aiohttp` / `aiohttp.ClientSession()` usage) — acceptable for current code.

## 5. Excess notes

- F9 duplicate `test_alert_instruction_doc_requirements` could be removed after moving its one unique term into `tests/test_docs.py:113-141`.
- F8 duplicate `FakeContent`/failing-content classes could move to shared test support; one copy should honor `read(n)` consistently.
- `mcp_weather/README.md` / `mcp_weather/features/README.md` updates also list `daily_weather` and pre-existing shared modules beyond the alert feature; this is catch-up required by the new `test_module_readmes_and_compose_reference_all_features` in Task 3.4, so no separate finding.
- No new abstraction with one caller was identified as unjustified; the small service helpers are cohesive and align with the existing service style.
