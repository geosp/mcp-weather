## Major

1. **Major — Alert urgency sort order is undefined**  
   **Location:** `plan.md` R6 (line 136), D2 (line 174); `notes.md` D7 (lines 207–210).  
   **Wrong:** The deterministic alert ordering contract defines the severity rank map but never defines the rank order for urgency values. `notes.md` says “then urgency same ranks,” which cannot be applied to NWS urgency values (`Immediate`, `Expected`, `Future`, `Past`, `Unknown`). Two implementations can therefore produce different normal alert orderings, and tests cannot pin the required order.  
   **Evidence:** Severity is explicitly mapped (`Extreme=0, Severe=1, Moderate=2, Minor=3, Unknown=4`), but no analogous mapping is given for urgency anywhere in R6, D2, D7, or notes D7, despite R6 requiring sorting by “urgency rank.”

2. **Major — Legacy `timezone="auto"` conflicts with required `unsupported` classification**  
   **Location:** `plan.md` R5 (line 127), R7 (line 142), D3 (line 178); `notes.md` D2 (lines 91–92), D3 (lines 117–119); phase 3 task 3.2.  
   **Wrong:** The plan explicitly supports legacy cache entries with timezone `"auto"` and says missing/unparseable timezone makes alerts `unavailable`. But a valid NWS `/points` 404/400 `InvalidPoint` response carries no `properties.timeZone`, so a legacy entry with `"auto"` cannot resolve a timezone. The same `/points` response is required by R5/R7 to produce `status: unsupported` with `coverage.supported: false`. The plan gives no precedence or timezone fallback for this case, leaving status/coverage/timezone behavior contradictory for a path the plan promises to support.  
   **Evidence:** Notes D2 states `/points` invalid-point responses have no timezone and “Legacy cache timezone `"auto"` uses `/points` `properties.timeZone`; missing/unparseable timezone -> `unavailable`,” while R5/R7 require valid invalid-point Problem Details to yield `unsupported` and `coverage.supported: false`. The plan also does not state how `WeatherAlertsResponse.timezone` is populated for that result.

## Minor

3. **Minor — `coverage.scope` and `coverage.provider` values are not pinned**  
   **Location:** `plan.md` Terms Coverage (lines 66–69), D4 (line 182), R8 (line 150); `notes.md` D2 (lines 81–84), D4 (line 144).  
   **Wrong:** `coverage.scope` is a required field in the public response schema and “coverage labels” are part of the contract, but no allowed value, format, or meaning is specified; `coverage.provider` is also not explicitly pinned even though the top-level alert `provider` is pinned to `NWS`. Implementations and instructions can diverge without a contract violation.  
   **Evidence:** Notes D4 lists `coverage` fields including `scope`; notes D2 says coverage always has `provider`, `scope`, `supported` and that “the coverage scope is stated in the response/instructions,” but never states a value for either coverage label.

4. **Minor — ADR-0002 departure is recorded only after the phase that implements it**  
   **Location:** `plan.md` D7 (line 194), Decision log (line 253); phase 3 tasks 3.2–3.3; phase 4 task 4.1.  
   **Wrong:** Phase 3 implements typed `unavailable` results for alert provider failures, deliberately extending ADR-0002, but the required `docs/decision-log.md` entry is scheduled only in phase 4 task 4.1. Phase 3 implementation and its implementation review therefore apply an accepted-ADR departure before the recorded decision exists, contrary to D7’s “record in `docs/decision-log.md` during implementation.”  
   **Evidence:** No phase 3 task updates `docs/decision-log.md`; phase 4 task 4.1 is the only task that adds the entry.

5. **Minor — Malformed-200 decode rule does not cover geocoding ContentTypeError**  
   **Location:** `plan.md` D7 (line 194); `notes.md` D7 (lines 199–202); phase 1 task 1.3; `mcp_weather/geocoding_service.py:235,393`.  
   **Wrong:** D7/notes D7 state that malformed 200 JSON/content-type responses should decode outside the network exception block so `ContentTypeError`/JSON errors map to `internal_error`, but the task scopes that change to the `WeatherService`/shared forecast helper. Geocoding still decodes `await resp.json()` inside `except (ClientError, TimeoutError)`, so a malformed content type continues to map to `ToolError("Geocoding service unavailable")` (`tool_error`) rather than `internal_error`.  
   **Evidence:** `mcp_weather/geocoding_service.py` calls `resp.json()` inside the network `try` and catches `ClientError` afterwards; `ContentTypeError` subclasses `ClientError`. Phase 1 task 1.3 only names the forecast helper, and phase 3 keeps geocoding failures as `tool_error`.

## Nits

- **Nit —** Phase 3 task 3.4 again adds the daily instructions path to `LAUNCH_DOCS`, which phase 2 task 2.4 already adds.
- **Nit —** R6/notes D7 wording “case variants rank as Unknown” should clarify that known severities/urgencies match case-insensitively to their known rank and only variants of “unknown” map to Unknown.
- **Nit —** Pin precedence for `WeatherAlert.id` (`properties.id` vs `feature.id`) and `source_id` (`@id` vs feature id) when both exist and differ.