# Contract review — phase 02 (daily forecasts)

Diff reviewed: `45386b0..5bac700`. Phase-delivered requirements: R2, R3. Relevant Decisions: D1 (daily part), D3, D4 (daily), D5 (daily), D6 (daily), D7 (daily). Task coverage: 2.1–2.4.

**Verdict:** No Blocker or Major findings. The implementation matches R2/R3 and the applicable Decisions. Tests run: `152 passed` across `test_weather_service.py`, `test_contract.py`, `test_provider_errors.py`, `test_docs.py`, `test_server.py`.

**Unlisted triggers:** none. The diff touches `architecture` and `public-contract`, both listed in the plan's `triggers`. No migration, persistence, concurrency, security, or distributed-side-effect change beyond the existing geocoding cache usage.

---

## 1. Promise inventory

### R2 · Units are explicit, validated, and exposed

| Promise / scenario | Enforcement | Test that fails if broken |
|---|---|---|
| R2 core: daily accepts `units` in `metric`/`imperial`/`auto`, default metric, reports effective `unit_system`, preserves provider precision | `models.py:26-29`, `tool.py:34-35`, `weather_service.py:597-601`, `units.py:164-178,193-211`, mapping `weather_service.py:549-592`; no rounding in `_array_number` `weather_service.py:176-184` | `test_weather_service.py:840-895` (default metric + values), `:920-970` (auto/imperial), `test_contract.py:650-710`; hourly shared units paths phase 1 `test_weather_service.py:515-548` |
| Given no `units` → metric | Defaults `models.py:28`, `tool.py:35`, `weather_service.py:601`; `resolve_unit_system` `units.py:176-178` | `test_weather_service.py:840-854`, `test_contract.py:650-660` |
| Given explicit/auto units: temp `°C/°F`, wind/gusts `km/h/mph`, precip `mm/in`, probability `%`, direction `°`, UV independent; raw metadata validated; floats preserved | Raw tables `units.py:12-65`, section keys `:98-149`, validation `:229-248`; daily validation call `weather_service.py:639`; mapping `:565-592` | `test_weather_service.py:920-970`, `:973-1009`, `:1057-1069`, `test_contract.py:671-710` (units/nulls; fractional values asserted at `test_weather_service.py:872,884`) |
| Given auto + US/legacy US name → imperial; non-US/unknown → metric; location alone never selects units | `units.py:151,154-178`; daily call passes `units` directly `weather_service.py:612-614` | `test_weather_service.py:920-970`; shared `:541-548`; default US metric `:840-850` |
| Given invalid enum, metadata mismatch, or null measurements → invalid enums rejected, mismatch is malformed/internal_error without relabeling, nulls stay null with expected units | `Literal` `tool.py:35`; `UnitChoice` `models.py:27`; `resolve_unit_system` raises `units.py:176-177`; mismatch `units.py:229-248` called at `weather_service.py:639`; null helpers `:222-225,237-247,483-499`, mappings `:541-592` | `test_contract.py:650-668,724-732,629-647`; `test_weather_service.py:973-1009,1057-1069,1059-1069` |

Note: snowfall/snow-depth mapping is not present in the daily model by design (D4 `DailyForecast` inventory); it remains covered by phase 1 hourly/current tests.

### R3 · Daily forecasts are typed, chronological, and bounded

| Promise / scenario | Enforcement | Test that fails if broken |
|---|---|---|
| R3 core: signature `get_daily_weather(location, days=7, units="metric")`; chronological provider-intended records; `date` uses request-time `utc_offset_seconds` not `zoneinfo`; sunrise/sunset IANA-converted | `tool.py:32-36`; service `weather_service.py:597-665`; loop/truncation `:539`; date `:544-546` + `time_utils.py:58-65`; sunrise/sunset `:587-588` | `test_weather_service.py:840-895` (chronological dates), `:1086-1107` (DST label vs IANA sunrise/sunset), `:1110-1130` (fractional offset) |
| Given `days` 1–16/default 7 → include date, code/label, max/min temp and feels-like, max precip probability, precip total, max wind/gusts, dominant direction, sunrise/sunset, max UV in requested units | `models.py:26,40-56,93`; `tool.py:34`; request params `weather_service.py:320-322`; mapping `:539-592`; response `:645-658` | `test_weather_service.py:840-895,898-917,1012-1021`; `test_contract.py:225-263,650-668` |
| Given invalid horizons/enums or missing values → safe rejection; missing measurements null, never zero/clear skies | Tool schema `tool.py:32-46`; model `models.py:26-29`; service validation `weather_service.py:158-161,603-604`; null helpers `:214-235,483-499`; mappings `:541-592` | `test_contract.py:650-668,724-732`; `test_weather_service.py:973-1009,1133-1141` |
| Given shorter value arrays, malformed daily core (`daily` missing/non-object; `daily.time` missing/non-list/wrong-type), or valid short `daily.time` → nulls, `internal_error`, fewer/zero records without fabrication | `_value_array` `weather_service.py:214-220`; core checks `:509-521`; service checks `:630-643`; loop `:539` | `test_weather_service.py:1012-1021` (short/empty), `:1024-1054` (malformed core), `:1086-1107` (DST fixture) |

### Decisions and tasks

| Promise / rule | Enforcement | Test |
|---|---|---|
| D1 daily: `_fetch_weather` daily branch uses `DAILY_VARIABLES`/`forecast_days`, unixtime, no hourly/current; core split; provider-offset date; IANA sunrise/sunset; DST limitation documented | `weather_service.py:72-77,291-322,474-595`; `time_utils.py:58-65`; instructions `instructions.md:62-67` | `test_weather_service.py:898-917,1024-1054,1086-1130`; `test_contract.py:225-263` |
| D3 daily: raw unit metadata validation, canonical display mapping, auto resolution, legacy `auto` timezone request/validation, malformed timezone/metadata → internal_error | `units.py:12-65,98-149,164-178,229-248`; `weather_service.py:612-640` | `test_weather_service.py:920-970,1057-1069,1072-1083,1024-1054`; shared `:541-548` |
| D4 daily schema: exact top-level fields, exact `DailyForecast` fields, compat exports, `current_source` absent | `models.py:23-107`; response build `weather_service.py:645-658`; re-exports `mcp_weather/models.py:7-10,34-36`, `features/__init__.py:8-10`; registration `server.py:23,100` | `test_contract.py:225-263,520-547,671-710`; `test_server.py:69-83` |
| D5 daily: per-call `request_id` in success result, correlated tool/service logs, reuse of outer middleware ID, no raw-body logging | Tool `tool.py:37-73`; service `weather_service.py:605-606,660-664`; shared `shared/correlation.py:31-56` | `test_contract.py:735-754`; `test_weather_service.py:1144-1157`; shared middleware `test_contract.py:588-626`; provider log redaction `test_provider_errors.py:341-357` |
| D6 daily: documented daily variables only, mapping from documented provider keys, null preservation, unknown WMO code, no inference | `weather_service.py:72-77,291-361,501-595`; shared `_format_weather_code` `:163-166` | `test_weather_service.py:840-895,973-1009,1024-1054`; **exact variable-list assertion is missing — F4** |
| D7 daily: signature bounds/Literal → invalid_arguments; `LocationRequest` → Invalid location before provider calls; malformed 200/body-read taxonomy; malformed core → internal_error; provider failures fixed ToolError | `tool.py:32-46`; `models.py:23-29`; `weather_service.py:158-161,291-361,597-665` | `test_contract.py:650-668,724-732,629-647,400-437,493-517`; `test_provider_errors.py:313-332`; `test_weather_service.py:1133-1141` |
| Task 2.4 / R9 part: daily instructions cover horizon, partial today, uncertainty, most-severe code vs warning, probability-max meaning, fixed-offset/DST limitation, units, provenance, nulls; `LAUNCH_DOCS` entry | `mcp_weather/features/daily_weather/instructions.md:10-70`; `tests/test_docs.py:14` | `test_docs.py:85-107` (partial wording pinning; Nit below) |

---

## 2. Universal claims — every applicable place checked

- **"only documented daily variables"**: request is built only in `_fetch_weather` (`weather_service.py:304-322`); `DAILY_VARIABLES` is `:72-77`. No other daily request path. Code matches notes; test does not pin the exact list (F4).
- **"never zero/clear skies" for missing measurements**: all daily measurement mappings use `_array_number` (`:222-225`), missing array/key → `[]` (`:214-220`), missing `weather_code` → `None` (`:186-195,541-548`), missing direction → `None` (`:540,583-586`), missing sunrise/sunset → `None` (`:483-499`). Checked every field in `_build_daily_forecast`; no defaults.
- **"every record / all days"**: only loop is `range(min(len(parsed_times), days))` (`:539`), preserving provider order and clamping to requested horizon. No other record construction.
- **"every malformed core"**: `daily` non-object checked at `:509-510` and `:630-632`; `daily.time` missing/non-list at `:511-512`; wrong-type epochs validated at `:514-521`; non-list value arrays at `:214-220`; invalid numbers at `:176-184`; invalid weather codes at `:186-195`; invalid sunrise/sunset epochs at `:495-498`; invalid/missing `utc_offset_seconds` at `:474-481`; invalid/missing timezone at `:634-637`; metadata mismatch at `:639`. All raise `MalformedProviderPayloadError` → kit `internal_error`.
- **"all date labels use provider offset, not zoneinfo"**: only date construction is `format_provider_date` (`time_utils.py:58-65`) called at `weather_service.py:544-546`; `tz` is used only for sunrise/sunset (`:587-588`) and response `timezone`. Checked.
- **"every result carries `request_id`"**: daily tool enters/reuses context `tool.py:48`, service enters/reuses context `weather_service.py:605`, response sets `request_id=request_id` `:656`. Errors are kit envelopes and intentionally omit it.
- **"all provenance"**: `forecast_source`/`data_source` defaults `models.py:96-103`; service does not override; no `current_source` field exists in the model. Checked.
- **"all logs correlated / no raw bodies"**: daily logs use `correlation_log` (`tool.py:40-72`, `weather_service.py:606,660-664`); no raw upstream bodies are interpolated; provider fetch logs are shared `_fetch_weather` (`:327-360`). Checked.
- **"all daily geocoding cached"**: only geocoding call is `get_location_coordinates(session, location)` with default caching (`weather_service.py:609-611`); no cache bypass in phase 2.
- **"every place units map"**: daily mapping `weather_service.py:549-592`: temperature and feels-like use `profile.temperature`; precipitation total uses `profile.precipitation`; wind speed/gusts use `profile.wind_speed`; probability hardcodes `%`; wind direction degrees/cardinal; UV hardcodes `"UV index"`. Checked.
- **"all tests offline"**: no new `ClientSession` binding added; daily uses existing guarded `mcp_weather.weather_service.ClientSession` (`tests/conftest.py:34-42`) and `wire_weather` fake session (`test_weather_service.py:308-324`). Checked.

No promise has zero enforcing code.

---

## 3. Observability

- **Observed well:** unit metadata mismatch/missing/null (`test_weather_service.py:973-1069`), auto US/legacy/non-US (`:920-970`), provider float precision (`:872,884`), DST date label vs IANA sunrise (`:1086-1107`), fractional offset (`:1110-1130`), malformed daily core (`:1024-1054`), request IDs/log extras (`test_contract.py:735-754`, `test_weather_service.py:1144-1157`). The DST test deliberately uses an epoch that `zoneinfo` would shift, so it genuinely observes provider-offset labeling.
- **Not observed:** daily tool → real `WeatherService` wiring. All FastMCP tests replace `get_daily_weather` with `fake_daily_weather` (`test_contract.py:185-186`), and all service tests call the service directly (`test_weather_service.py:840-1166`). A cross-layer signature or response drift would pass both suites. This is F1.
- **Not observed:** exact daily variable list; test only checks `"weather_code" in str(params["daily"])` (`test_weather_service.py:892`). Adding an undocumented daily variable would pass. This is F4.
- **Partially observed / branches untested:** malformed sunrise/sunset epoch (`weather_service.py:495-498`), non-finite `utc_offset_seconds` (`:479-480`), direct service call with invalid `units` (rejected only after geocoding at `weather_service.py:609-614`), and removal of specific limitation sentences from instructions (`test_docs.py:85-107` reports `IANA timezone` already present in Features at `instructions.md:17`). These are Nit items below.

---

## 4. Reuse and placement

### Production additions

| Added item | Location | Reuse / duplicate assessment |
|---|---|---|
| `daily_weather` package | `features/daily_weather/__init__.py:1-9` | Mirrors `hourly_weather/__init__.py`/`geocoding/__init__.py`; correct placement. |
| `DailyWeatherRequest` | `models.py:23-29` | Reuses `LocationRequest`, `UnitChoice`; good. |
| `DailyForecast` | `models.py:37-56` | Reuses `Measurement`, `WindDirection`; exact D4 fields; good. |
| `DailyWeatherResponse` | `models.py:86-107` | Reuses `Coordinates`, `UnitSystem`, existing field conventions; good. |
| `register_tool` / `get_daily_weather` handler | `tool.py:27-73` | Duplicates `hourly_weather/tool.py:27-73` almost line-for-line (validation, error mapping, `request_context`, logging). See F2. |
| `format_provider_date` | `shared/time_utils.py:58-65` | No equivalent existed; placed with time helpers. Single caller and re-parses epochs already validated (`weather_service.py:515-521,544-546`) — N3. |
| Daily unit tables | `shared/units.py:28-37,54-63,98-109,138-148` | Extended existing tables rather than duplicating validation; correct placement. |
| `DAILY_VARIABLES` | `weather_service.py:72-77` | Mirrors `HOURLY_VARIABLES`; exact documented keys match notes. |
| `_validate_days` | `weather_service.py:158-161` | Duplicates `_validate_hours` `:153-156`. See F5. |
| `_fetch_weather` extension | `weather_service.py:291-322` | Good: parameterized helper reused by hourly and daily; no second fetch path. |
| `_parse_utc_offset_seconds` | `weather_service.py:474-481` | Duplicates `_number_or_none` `:176-184` for bool/type/finite checks — N2. |
| `_array_local_time` | `weather_service.py:483-499` | Overlaps epoch parsing/formatting in `_parse_current_time` `:237-247` — N4. |
| `_build_daily_forecast` | `weather_service.py:501-595` | Distinct daily shape; reuses array helpers and unit profile. Parallels but does not duplicate hourly mapping. |
| `get_daily_weather` service | `weather_service.py:597-665` | Duplicates request/location/unit/timezone/fetch/response scaffold from `get_weather` `:667-744` — F3. |

### Test additions

| Added item | Location | Assessment |
|---|---|---|
| `daily_unit_metadata`, `daily_provider_payload`, `wire_weather` extension | `test_weather_service.py:223-324` | Hardcoded daily expectations act as an oracle; `wire_weather` reuses fake session. `daily_unit_metadata` mirrors `unit_metadata` `:85-149`; separate tables acceptable. |
| Daily service tests | `test_weather_service.py:840-1166` | Cover defaults, bounds, trim, auto/legacy, nulls/codes, short/empty, malformed core, metadata, legacy timezone, DST/fractional, pre-network validation, correlation, horizon guard. Distinct protections. |
| `sample_daily_response`, `fake_daily_weather`, daily contract tests | `test_contract.py:94-124,169-186,650-754` | Reuse `build_app`; model/schema/log tests distinct. Integration gap F1. |
| Daily provider-error tests | `test_provider_errors.py:313-332` | Required by task 2.2 for daily branch; repeat shared helper branches with `days` parameter. |
| Daily doc test / `LAUNCH_DOCS` | `test_docs.py:14,85-107` | Required by task 2.4; wording coverage has minor gaps (Nit). |
| Renamed three-tool server test | `test_server.py:69-83` | Required task 2.3 update. |

---

## 5. Excess

- **Docs:** only the required `daily_weather/instructions.md` plus plan/phase status ticks; no out-of-scope docs. No verbose restatement beyond task 2.4.
- **Tests:** daily provider-error tests and daily cases in generic contract error-mapping tests (`test_contract.py:493-517,629-647`) partly repeat shared server/helper coverage, but task 2.3 explicitly asks the tool-list/field-set/assertion tests to move to three tools, and the contract cases exercise the new daily handler's validation/log path. Acceptable; no removal recommended.
- **Abstractions:** `format_provider_date` has one caller and no direct test; see N3.
- **Log assertions:** new tests assert request IDs/extras only, not log text or internal call order; good.

---

## 6. Findings

### F1 — Minor: daily tool→real service wiring is never exercised through the MCP boundary
- **Location:** `tests/test_contract.py:185-186` (`monkeypatch.setattr(service.weather_service, "get_daily_weather", fake_daily_weather)`), `tests/test_weather_service.py:840-1166` (real service called directly); production call `mcp_weather/features/daily_weather/tool.py:55-57`, `mcp_weather/weather_service.py:597-665`.
- **Requirement:** R3 / Task 2.3 (wire server/service/exports; dynamic `call_tool` for daily); D7.
- **Failure scenario:** If the tool's service invocation drifts from the real service signature (for example `get_daily_weather` parameter names change, or the tool passes an unexpected keyword), or if the service returns a schema that no longer matches the tool's declared `DailyWeatherResponse`, all FastMCP tests still pass because they substitute `fake_daily_weather` with a fixed sample, and all service tests still pass because they bypass the tool/server. A real client call then raises `TypeError` or fails output conversion at runtime.
- **Evidence:** Every FastMCP path uses `fake_daily_weather` (`test_contract.py:169-186`); no test creates a `WeatherMCPService` with a real `WeatherService` and invokes `get_daily_weather` through `Client`. The `fake_weather`/`fake_geocode` pattern predates this phase, so the existing suite has the same blind spot for hourly/geocoding; daily adds a new production path with the same gap.
- **How to expose:** Add one integration test that initializes `WeatherMCPService`, mocks only the HTTP/session/geocoding boundary (e.g., extend `wire_weather` or set a fake session for `mcp_weather.weather_service.ClientSession`), calls `get_daily_weather` through `Client(app)` in eager and dynamic mode, validates `structured_content` against the tool output schema, and asserts `request_id`/log correlation. That would catch wiring and schema drift.

### F2 — Minor: daily tool handler duplicates the hourly tool handler
- **Location:** `mcp_weather/features/daily_weather/tool.py:27-73` vs `mcp_weather/features/hourly_weather/tool.py:27-73`.
- **Requirement:** R3/Task 2.3, D5, D7.
- **Failure scenario:** A future fix to tool validation/error handling, log sanitization, or correlation scope is applied to `hourly_weather/tool.py` but not `daily_weather/tool.py` (or vice versa). For example, if hourly later maps a validation error to a different safe message or adds an extra audit log, daily behavior diverges while both tools are advertised under the same error/log contract. A user calling one tool sees different error/log semantics for identical invalid input.
- **Evidence:** The two handlers are structurally identical: `try: DailyWeatherRequest(...) except ValidationError -> ToolError("Invalid location")`, `with request_context()`, called/completed/error `correlation_log` calls, and `except ToolError/Exception` handling; only the tool name, model, service call, and log text differ (`daily tool.py:37-73` vs `hourly tool.py:37-73`).
- **How to expose:** Extract a shared handler helper/decorator in `mcp_weather/features` or `shared` that parameterizes tool name, request model, service call, and log messages; alternatively add parity tool-level tests for invalid location, validation error, provider `ToolError`, and unexpected `RuntimeError` across both tools (some existing `test_contract.py:316-333,400-437,493-517` already exercise both via parameterization, which limits immediate risk but does not prevent source drift).

### F3 — Minor: `get_daily_weather` duplicates the location/unit/timezone/fetch/response scaffold of `get_weather`
- **Location:** `mcp_weather/weather_service.py:603-627` and `:629-658` vs `:673-698` and `:700-737`.
- **Requirement:** R2/R3, D3, D6, Task 2.2 (shared `_fetch_weather` flow; keep hourly and daily behavior aligned).
- **Failure scenario:** A change to geocoding-cache policy, legacy timezone handling, unit resolution order, or `request_context` placement is made in only one forecast method. For example, if `get_weather` later changes `tz_for_request` normalization or geocoding cache bypass while `get_daily_weather` keeps the old block, the same location and cache entry produce different request timezones/effective units between hourly and daily. Both methods also validate/use response timezone and provider metadata in similar but separate sequences (`:634-643` vs `:706-720`), so error ordering can drift.
- **Evidence:** The blocks are near-identical: `_validate_location`/`_validate_*` → `request_context` → `ClientSession` → `get_location_coordinates` → `resolve_unit_system(units, country_code, country)` → `tz_for_request` parse/auto fallback → `_fetch_weather`; then `ensure_utc(self._clock())`, response timezone parse/validation, unit validation, response construction, success log.
- **How to expose:** Extract a shared `_resolve_location_and_fetch(...)` helper (or shared unit/timezone preparation) used by both `get_weather` and `get_daily_weather`, or add a parity test running both methods against the same fake cache/location/auto/legacy-timezone fixtures and asserting identical request params and error mapping.

### F4 — Minor: D6's exact daily variable list is not pinned by tests
- **Location:** `mcp_weather/weather_service.py:72-77,322`; `tests/test_weather_service.py:891-892`.
- **Requirement:** D6 ("Request documented current/hourly/daily variables only"; notes D1 daily variable list) and R3.
- **Failure scenario:** An undocumented or unused daily variable (for example `precipitation_hours` — explicitly removed during design review — or `rain_sum`) is added to `DAILY_VARIABLES`. The existing test only checks `"weather_code" in str(params["daily"])`, so it passes; the server then requests/serializes extra provider data, grows payload, and violates the documented request contract without any failing test.
- **Evidence:** `DAILY_VARIABLES` is defined at `weather_service.py:72-77`; the only daily variable assertion is `assert "weather_code" in str(params["daily"])` at `test_weather_service.py:892`; no test asserts the exact comma-separated set or absence of `hourly`/`current` variables beyond `"hourly" not in params`.
- **How to expose:** Assert `set(str(params["daily"]).split(",")) == {expected documented keys}` in `test_get_daily_weather_defaults_fields_and_params`, and similarly pin daily variables for metric/imperial if desired. A parametrized expected-list test would fail immediately on extra/removed variables.

### F5 — Minor: `_validate_days` duplicates `_validate_hours`
- **Location:** `mcp_weather/weather_service.py:158-161` vs `:153-156`.
- **Requirement:** R3/D7 (bounded horizons), Task 2.2.
- **Failure scenario:** Bounds/type rules drift between hourly and daily direct service calls. For example, a later fix allowing `int` subclasses or changing bool handling in `_validate_hours` is not mirrored in `_validate_days`, so `get_daily_weather(..., days=True)` or a numeric type behaves differently from `get_weather(..., hours=...)`; tests cover `days` bool but not every future rule.
- **Evidence:** Both are four-line checks with identical structure (`isinstance(bool) or not isinstance(int) or not lower <= value <= upper`) differing only in bound and error message.
- **How to expose:** Replace with one `_validate_bounded_int(value, field, minimum, maximum)` used by both, or add a parameterized validator test over both methods for `True`, `"7"`, `7.0`, lower-1, upper+1.

### Nits (one line each)

- **Nit — `mcp_weather/weather_service.py:474-481` vs `:176-184` (D1/R3):** `_parse_utc_offset_seconds` reimplements the bool/int/float/finite validation of `_number_or_none`; reuse it and treat `None` as malformed so numeric validation rules cannot drift.
- **Nit — `mcp_weather/weather_service.py:483-499` vs `:237-247` (D1/D6):** `_array_local_time` duplicates the epoch-to-malformed-to-local formatting wrapper in `_parse_current_time`; share one epoch-to-local helper so wrong-type epoch handling cannot diverge between current time and sunrise/sunset.
- **Nit — `mcp_weather/weather_service.py:515-521,544-546` and `shared/time_utils.py:58-65` (D1):** `_build_daily_forecast` validates every `daily.time` epoch and then `format_provider_date` parses the same raw epoch again; store parsed `datetime`s (or parse once) to avoid duplicate parsing and a single-caller helper whose error path is only indirectly tested.
- **Nit — `mcp_weather/features/daily_weather/tool.py:34` and `models.py:26` vs Task 2.3 exact signature (R3/D7):** Task 2.3 specifies `days: Annotated[int, Field(ge=1, le=16)]`, but implementation uses `StrictInt`; this is stricter (rejects `"7"`/`7.0`) and consistent with hourly/tests, so reconcile the plan/task wording or the signature rather than leaving an unexplained mismatch.
- **Nit — `mcp_weather/weather_service.py:609-614` (R2/D7):** A direct service call with invalid `units` is rejected by `resolve_unit_system` only after geocoding (unlike location/days, validated before network); add a pre-network unit check or a service test asserting no session call on invalid units.
- **Nit — `tests/test_weather_service.py:1024-1054,1086-1130` (R3/D1):** The malformed-sunrise/sunset-epoch branch (`_array_local_time` `:495-498`) and non-finite `utc_offset_seconds` branch (`:479-480`) have no failing-path test; add one sentinel case each to pin malformed-provider classification.
- **Nit — `tests/test_docs.py:85-107` (Task 2.4):** The doc test checks `IANA timezone`, which already appears in Features `instructions.md:17`, and does not check today's partial aggregate, longer-range uncertainty, or the sunrise/sunset IANA conversion sentence; deleting those notes lines can pass the test, so add distinctive phrases.
- **Nit — `mcp_weather/features/daily_weather/instructions.md:26-28` (R9/Task 2.4):** It directs users to "the dedicated weather alerts tool" before phase 3 registers `get_weather_alerts`; acceptable because phases ship together, but wording could say "when available" or name the future tool.
- **Nit — `tests/test_weather_service.py:223-245` vs `:85-149` (reuse):** Daily unit metadata fixture mirrors the existing current/hourly fixture with separate hardcoded tables; intentional as a test oracle, but if the raw-unit contract grows, both fixtures need updating together.
