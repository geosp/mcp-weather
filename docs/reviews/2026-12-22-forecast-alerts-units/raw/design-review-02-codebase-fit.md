# Review Report

## Blocker

None.

## Major

1. **Major — `coverage.supported` is contradictory on `unavailable` after `/points` succeeds**  
   - **Location:** `plan.md` R5 (line 120) vs. Terms “Coverage” (line 68), `notes.md` D2 (lines 70–77), `phases/03-alerts.md` 3.1 (lines 27–28).  
   - **What is wrong:** R5 says any timeout/HTTP/network/malformed/unverified coverage **or alerts** produces `status: unavailable`, `alerts: null`, and `coverage.supported: null`. But Terms and notes D2 say `supported` is null only “when `/points` coverage could not be verified”; after `/points` returns 200 and `/alerts/active` times out or is malformed, `/points` *was* verified, so a reader following D2/3.1 can return `supported: true` or is left without a defined value.  
   - **Evidence:** `plan.md:120` requires null for all unavailable cases; `notes.md:70-77` says “true success, false unsupported, null when `/points` coverage could not be verified”; `phases/03-alerts.md:27-28` says null only when coverage is unverifiable.  
   - **Risk:** The public alert contract and R5 tests can disagree on a normal provider-failure path.

2. **Major — R9’s instruction safety contract has no meaningful verification**  
   - **Location:** `plan.md` R9 (lines 148–149), `phases/03-alerts.md` 3.4 (lines 51–56), `phases/04-docs-release.md` 4.1 (lines 23–28), `tests/test_docs.py` (lines 18–45).  
   - **What is wrong:** R9 requires hourly/daily/alert/server instructions to require `get_weather_alerts`, explain status semantics, and forbid claiming safety solely from no returned alerts. The tasks only verify that “doc/instruction scan tests pass”; the existing `tests/test_docs.py` checks only stale strings (`/mcp/`, `Dictionary`, `MIT`), license, and README interface terms. Nothing asserts the alert-safety wording, so a later edit deleting that guidance would leave the suite green.  
   - **Evidence:** `plan.md:148` states the safety contract; `tests/test_docs.py:18-45` contains no instruction-content assertions; `phases/03-alerts.md:55-56` only says “doc/instruction scan tests pass.”  
   - **Smallest check:** Extend `tests/test_docs.py` to assert the required alert guidance/status/no-all-clear wording across `hourly_weather`, `daily_weather`, `weather_alerts`, and server instructions.

## Minor

1. **Minor — R9 requires alert guidance in geocoding instructions, but no task updates them for it**  
   - **Location:** `plan.md` R9 (line 148), `phases/03-alerts.md` 3.4 (line 52), `phases/04-docs-release.md` 4.1 (line 28), `mcp_weather/features/geocoding/instructions.md`.  
   - **What is wrong:** R9 lists “hourly/daily/alert/geocoding/server instructions” as requiring alert guidance, but task 3.4 updates only hourly/daily/server instructions, and task 4.1 only requires geocoding instructions to document `request_id`. Either narrow R9 or add a geocoding-instructions task/check.  
   - **Evidence:** `plan.md:148` names geocoding instructions; `phases/03-alerts.md:52` omits them; `phases/04-docs-release.md:28` only says “geocoding instructions include `request_id`.”

2. **Minor — No task records the ADR-0002 departure or interface changes in `docs/decision-log.md`**  
   - **Location:** `plan.md` D7/Decision log (lines 187, 248), `notes.md` D7 (line 188), “Impact” (lines 220–224); project rule `AGENTS.md:22`; existing `docs/decision-log.md:7`.  
   - **What is wrong:** D7 deliberately extends ADR-0002 for alert provider failures, and notes D7 explicitly says to record that departure in `docs/decision-log.md` during implementation. No phase task edits `docs/decision-log.md`; Impact also omits it. The current project decision log still says malformed provider payloads remain unexpected `internal_error`, which conflicts with alert malformed data returning `unavailable`.  
   - **Evidence:** `notes.md:188` says “record the departure in `docs/decision-log.md` during implementation”; `AGENTS.md:22` requires recording interface/constraint changes there; `docs/decision-log.md:7` states the conflicting prior rule.

3. **Minor — Malformed 200 response decoding is not covered by D7’s `internal_error` guarantee**  
   - **Location:** `plan.md` D7 (line 187), `notes.md` D7 (lines 177–178), `phases/01-shared-hourly.md` 1.3 (lines 51–53), `mcp_weather/weather_service.py:202-222`, `tests/test_provider_errors.py:58-87`.  
   - **What is wrong:** D7/R1 promise malformed forecast payloads fail as `internal_error`. In the existing fetch path, `await resp.json()` is inside the `try` that catches `(ClientError, TimeoutError)`, and aiohttp’s `ContentTypeError` is a `ClientResponseError`/`ClientError`. A 200 response with a non-JSON content type therefore maps to `ToolError("Weather service unavailable")`, i.e. `tool_error`, not `internal_error`. Existing provider tests cover non-200, `ClientError`, `TimeoutError`, and a session-level `RuntimeError`, but not malformed JSON/content-type responses.  
   - **Guarantee/failure/existing tests/smallest check:** Guarantee is D7’s malformed-payload `internal_error`; failure is a 200 HTML/CDN page; existing tests miss it (`tests/test_provider_errors.py:58-87`); smallest check is a fake response whose `json()` raises `ContentTypeError` (or move decode outside the provider-network `except`) and assert `internal_error`.

4. **Minor — Daily tool signature in phase 2 is self-contradictory**  
   - **Location:** `phases/02-daily.md` 2.3 (lines 34–37).  
   - **What is wrong:** The task writes `days: Annotated[int, Field(ge=1, le=16)] = 7` and `units: Literal[...] = "metric"` followed by `? Use exact signature days: int = 7, units: Literal[...] = "metric" with Annotated bounds`. The question mark and contradictory type forms can lead an implementer to drop signature bounds, causing out-of-range `days` to be handled as `tool_error` instead of `invalid_arguments` (D7).  
   - **Evidence:** `phases/02-daily.md:34-37`; D7 `plan.md:187` requires signature bounds/Literal for `invalid_arguments`.  
   - **Fix/check:** State one exact signature, e.g. `location: str, days: Annotated[int, Field(ge=1, le=16)] = 7, units: Literal["metric", "imperial", "auto"] = "metric"`.

5. **Minor — Existing exact tool-list assertions are not assigned an update task**  
   - **Location:** `tests/test_contract.py:100`, `tests/test_server.py:69-78`; `phases/02-daily.md` 2.3, `phases/03-alerts.md` 3.3.  
   - **What is wrong:** Both existing tests assert the eager catalog is exactly `{get_hourly_weather, geocode_location}`. Phase 2 adds a third tool, so the suite fails before phase 3’s “exactly four tools” test is reached, yet phase 2 task 2.3 only says “no listing assertion breaks ADR-0001.” No phase task names updating `tests/test_server.py::test_eager_server_lists_both_weather_tools` or the exact-set assertion in `test_contract.py`.  
   - **Evidence:** `tests/test_contract.py:101` and `tests/test_server.py:78` from the repository; phase 2 task 2.3 verification is ambiguous.  
   - **Smallest check:** Add explicit task/assertion updates for three tools in phase 2 and four tools in phase 3.

6. **Minor — Headers/timeouts scope on `/points` is ambiguous**  
   - **Location:** `plan.md` R7 (line 134), `phases/03-alerts.md` 3.2 (lines 30–33), `notes.md` D2 (lines 52–56).  
   - **What is wrong:** Phase 3.2 attaches `User-Agent`, `Accept: application/geo+json`, and 15s/5s timeouts to the `/alerts/active` call, while `/points` is only described as gated/verified. NWS requires `User-Agent` on all API requests; omitting it on `/points` can produce 400/403, and phase 3.2 classifies 400/404 `/points` as `unsupported`, potentially making every alert lookup report unsupported.  
   - **Evidence:** `phases/03-alerts.md:30-33`; `notes.md:52-53` live probes used the headers for `/points` too; `plan.md:134` says requests (plural) carry documented headers/timeouts.  
   - **Smallest check:** Require the same headers/timeouts on both `/points` and `/alerts/active` and assert both in fake-session tests.

7. **Minor — R8 says all four results expose instants/provenance, but D4 adds only `request_id` to geocoding**  
   - **Location:** `plan.md` R8 (line 140) vs. D4 (lines 135–136), `phases/01-shared-hourly.md` 1.4 (lines 56–58), and R8 scenario 2 (line 142).  
   - **What is wrong:** R8’s opening sentence says all four results expose unambiguous instants, provenance, and correlation, while D4/task 1.4 only add `request_id` to `GeocodingResponse`; `retrieved_at`/provenance are explicitly scoped to forecast and alert results in the next bullet. A reader or test author can require fields that the model inventory does not define.  
   - **Evidence:** `plan.md:140` vs. `plan.md:135-136` and `plan.md:142`.  
   - **Fix/check:** Narrow the R8 opening sentence to the relevant result types or add the fields/requirements to `GeocodingResponse` explicitly.

8. **Minor — Output-size budget method is not reproducible**  
   - **Location:** `plan.md` R10 (line 156), `notes.md` D9 (lines 211–215), `phases/04-docs-release.md` 4.3 (lines 33–39).  
   - **What is wrong:** The record compares “serialized `structuredContent` bytes” for v0.4.0 vs. new `hours=12`, but does not specify JSON serialization settings (`separators`, encoding, `ensure_ascii`) or that both runs use the same location/time/weather fixture. Pretty-printed vs. compact JSON and different provider values can change byte counts enough to affect the ≤4× threshold.  
   - **Evidence:** `plan.md:156`, `notes.md:211-215`; Phase 4.3 repeats only “serialized `structuredContent` byte comparison” without a method.  
   - **Smallest check:** Specify the exact serialization command (e.g. `json.dumps(..., separators=(",", ":"), ensure_ascii=False).encode("utf-8")`) and the same location/time/fixture (or record both raw commands and outputs) in the demo record.

9. **Minor — R5’s “never cached with geocoding” guarantee has no named test**  
   - **Location:** `plan.md` R5 (line 121), `phases/03-alerts.md` 3.2 verification (lines 37–42).  
   - **What is wrong:** R5 requires alerts to be separate and never cached with geocoding. The task verification names fake-session cases, request IDs, and ordering, but no test asserts that two alert calls hit the provider twice or that the geocoding/cache store is unchanged by an alert lookup. A cache regression would not be caught by request-ID tests alone.  
   - **Evidence:** `plan.md:121`; `phases/03-alerts.md:37-42`; existing cache tests only cover geocoding (`tests/test_cache.py:73-99`).  
   - **Smallest check:** Add a fake-session test asserting per-call provider invocation count and unchanged cache contents for repeated `get_weather_alerts` calls.

10. **Minor — Legacy cache entries can lack `timezone`, not just `country_code`, and the plan does not resolve it**  
    - **Location:** `plan.md` Terms “Geocoding cache” (line 78) and task 1.1 (lines 28–30), `plan.md` D1 (line 163), `notes.md` D1 (line 20); `mcp_weather/location_data.py:54-70`, `tests/test_cache.py:55-61`.  
    - **What is wrong:** The plan says legacy entries lack `country_code` and remain readable, but existing legacy-shape tests omit `timezone` and `LocationData.from_dict` defaults it to `"auto"`. D1 requires `zoneinfo` serialization and resolved-timezone output; `ZoneInfo("auto")` fails, and an alert response built from a legacy cached `LocationData` could carry `timezone: "auto"` rather than an IANA zone. The plan does not state whether to use the provider-returned timezone, resolve `"auto"`, or reject legacy entries.  
    - **Evidence:** `mcp_weather/location_data.py:56-68` defaults missing timezone to `"auto"`; `tests/test_cache.py:55-61` exercises this; `plan.md:78` only mentions missing `country_code`.  
    - **Smallest check:** Add legacy-cache timezone test through hourly/daily/alerts (provider-resolved timezone or documented `"auto"` behavior).

11. **Minor — Missing current timestamp representation is inconsistent with the null-age requirement**  
    - **Location:** `plan.md` D4 (lines 114–116), R8 (line 142), `phases/01-shared-hourly.md` 1.3 (lines 48–49); `mcp_weather/features/hourly_weather/models.py:42`.  
    - **What is wrong:** Task 1.3 requires `current_age_seconds` to be null for a **missing** timestamp, but D4 keeps `CurrentConditions.time` as an existing required field and does not declare it nullable (or define an empty/unknown representation). A test for a missing `current.time` cannot construct a valid suggested model unless `time` is made nullable or the missing-time case is defined as malformed.  
    - **What to change:** State whether missing `current.time` makes the payload malformed or makes `time` nullable, and add the corresponding schema/null test and R8 wording.

12. **Minor — New request models should explicitly reuse shared `LocationRequest` validation**  
    - **Location:** `phases/02-daily.md` 2.1 (lines 23–26), `phases/03-alerts.md` 3.1 (lines 23–29), ADR-0002 Decision (`docs/adrs/0002-typed-tool-outputs-and-structured-errors.md:22-24`), `mcp_weather/shared/models.py:81-103`.  
    - **What is wrong:** The plan names new request/input models but does not state that `DailyWeatherRequest` and the alert request model inherit the shared `LocationRequest`, nor that the handler keeps the existing `ToolError("Invalid location")` mapping from the shared layer. ADR-0002 requires keeping `LocationRequest` validation in the shared layer; duplicating validation risks divergent bounds/error codes.  
    - **Smallest check:** Add explicit inheritance/`LocationRequest` reuse and shared invalid-location cases to the phase tasks.

13. **Minor — Daily retrieval task does not name a shared forecast fetch/validation helper**  
    - **Location:** `phases/02-daily.md` 2.2 (lines 27–31), `mcp_weather/weather_service.py:170-222` (`_fetch_weather` hardcodes hourly params and contains the raw-body/error branch), `phases/01-shared-hourly.md` 1.3–1.4.  
    - **What is wrong:** Daily retrieval is described as a new WeatherService path without saying it reuses the hourly forecast request/error/unit-metadata/log-redaction flow. Copying `_fetch_weather` would duplicate provider-error mapping, unit metadata validation, correlation logging, and log sanitization, allowing hourly and daily behavior to drift.  
    - **Smallest check:** Specify one parameterized provider fetch helper used by both hourly and daily, and verify shared error/log/unit tests exercise both.

14. **Minor — D7’s ADR-0002 departure needs explicit ADR/decision-log disposition**  
    - **Location:** `plan.md` D7 (line 187), Assumptions (line 199), Open questions (line 218); `docs/adrs/README.md:6`; ADR-0002 Decision (lines 20–24).  
    - **What is wrong:** The plan acknowledges the departure from ADR-0002’s “provider failures raise `ToolError`” rule in D7/Assumptions/Decision log, but does not state whether a new superseding ADR is required under `docs/adrs/README.md` (“Never edit an accepted ADR. A changed decision gets a new ADR that supersedes it.”) or whether this is intended as a tool-local decision-log exception. If accepted as a changed decision, the plan should allocate the ADR at close; if only an exception, say so explicitly.

## Nits

- **`phases/01-shared-hourly.md` 1.5 (line 65):** It says to add the hourly instruction path to `tests/test_docs.py` `LAUNCH_DOCS`, but that path is already present at `tests/test_docs.py:13`; remove the stale instruction.
- **`plan.md` D4 (line 111):** `requested_hours` “(or equivalent horizon metadata)” leaves the public hourly schema field name unpinned; pin `requested_hours` alongside `requested_days`.
- **`notes.md` D1 (lines 24–31):** It lists `snow_depth` among current selected variables, while R4/D4/D6 only model hourly snow depth; clarify whether current `snow_depth` is requested/mapped or drop it from the current list.
- **`plan.md` D2 (line 167):** “Rejected: … empty success” is ambiguous against R5/Terms allowing `status: success` with `alerts: []`; reword to say exactly which alternative is rejected.
- **`phases/01-shared-hourly.md` 1.3 (line 46):** “missing/non-list `current` or `hourly.time`” mislabels `current` (an object, not a list); say “missing/non-object `current` or missing/non-list `hourly.time`” to match `notes.md` D1.
- **`plan.md` R8 (line 143):** `is_day` appears in the provenance bullet although it is an R4 measurement field; move it out of the provenance bullet to avoid confusing model/provenance requirements.
- **`notes.md` D2/D4 (lines 74–78, 127–136):** Coverage metadata names `office`/`forecast_zone`/`county` without stating the exact NWS source keys (`cwa` vs `forecastOffice`, `forecastZone`, `county` URLs); pin the mapping in notes D4.
- **`phases/04-docs-release.md` 4.4 (lines 41–45):** Opening the PR is assigned without naming the `github-pr` skill required by AGENTS.md:39 to fill the PR template; reference the skill or its required outputs.