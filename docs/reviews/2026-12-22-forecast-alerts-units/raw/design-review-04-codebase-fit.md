## Blocker
None.

## Major

- **Severity:** Major  
  **Location:** `docs/plans/2026-12-22-forecast-alerts-units/plan.md:195` (D1), `notes.md:41-54`, `plan.md:114-117` (R1)  
  **Wrong:** The boundary algorithm uses `offset = tz.utcoffset(now)` where `now` is the injected UTC clock. `ZoneInfo.utcoffset()` interprets the datetime's wall fields when not converted to the zone; it does not reliably return the offset of the UTC instant. The `floor(...)+3600` formula also fails for fractional-offset DST transitions, returning a non-local-hour boundary instead of the smallest local-hour instant at/after now.  
  **Evidence:** Plan states: `offset = tz.utcoffset(now)`, `floor_local = floor((now_utc + offset) / 3600) * 3600`; notes call it “the smallest absolute local-hour instant at or after now, handling fractional offsets, spring-forward skips, and fall-back folds.” Reproduced: `ZoneInfo("America/New_York").utcoffset(datetime(2026,3,8,6,30,tzinfo=UTC))` yields `-4h` although the instant is `01:30 EST` (`-5h`). For `Australia/Lord_Howe` at `2026-10-03T16:00Z` and `2026-04-04T16:00Z`, the formula returns `03:30+11:00` and `02:30+10:30` instead of the local-hour boundary `03:00`. The algorithm needs the offset from `now.astimezone(tz)` and an explicit fractional-DST/boundary loop with frozen-clock tests.

- **Severity:** Major  
  **Location:** `plan.md:188` (R10), `phases/04-docs-release.md:37-41`, `notes.md:269-275`  
  **Wrong:** The output-size comparison requires v0.4.0 and the new version to call “the same frozen local Open-Meteo fixture (same location/time/fixture, reproducible commands)”, but the method does not state how one frozen fixture responds to the incompatible request/response shapes, nor how the new service freezes its clock against a fixed fixture. As written, a fixed fixture becomes stale as real time advances, so the recorded bytes/ratio is not reproducible.  
  **Evidence:** Current v0.4.0 sends `forecast_days=1` and no `timeformat` (`mcp_weather/weather_service.py:188-200`) and expects ISO strings (`HourlyForecast.time: str`, `mcp_weather/features/hourly_weather/models.py:67`), while D1 (`plan.md:195`) sends `forecast_hours=hours+1` and `timeformat=unixtime` and filters epochs against an injected clock. `notes.md:41-43` only says the clock is injected (`Callable[[], datetime]`); there is no server/config freeze, and the fixture server's request-conditional transformation is unspecified.

## Minor

- **Severity:** Minor  
  **Location:** `plan.md:158-159` (R6), `notes.md:103-105`, `plan.md:199` (D2)  
  **Wrong:** The R6 sort key is internally underspecified and partly contradicts D2. “Other strings rank after known casefold” has no severity/urgency casefold component in the stated key `(severity_rank, urgency_rank, id_missing, id_casefold, provider_index)`, so the relative order of two non-standard severity/urgency strings is not defined by the key. Separately, `id_missing` sorting contradicts `notes.md:103-105`, which says missing both IDs makes the feature malformed → `unavailable`, so returned alerts cannot have a missing `id`.  
  **Evidence:** R6 quotes both `other strings rank after known casefold` and the key without a severity/urgency casefold field; notes say “missing both IDs makes the feature malformed -> `unavailable`.”

- **Severity:** Minor  
  **Location:** `plan.md:223` (D8), `notes.md:251`, `phases/04-docs-release.md:30`  
  **Wrong:** The plan repeatedly says to document the `uv lock` command in `docs/AGENTS`, but no `docs/AGENTS` file exists; the project instructions live in root `AGENTS.md`.  
  **Evidence:** Repository has `AGENTS.md:42-52` (Checks) and no `docs/AGENTS` path; following the task literally creates a stray file or leaves the command undocumented.

- **Severity:** Minor  
  **Location:** `phases/01-shared-hourly.md:46-54`, `phases/02-daily.md:34-43`, `tests/test_contract.py:110-118,128-134,230`, `tests/test_provider_errors.py:318-346`, `tests/test_weather_service.py:39-84`  
  **Wrong:** Phase tasks name updating the old empty-forecast test and tool-list assertions, but not the existing tests that will fail under the new contract: exact field-set assertions in `test_contract.py`, direct `_fetch_weather(session, lat, lon)` calls in `test_provider_errors.py`, and old `_build_current_conditions`/`_build_hourly_forecast` expectations in `test_weather_service.py`.  
  **Evidence:** `test_contract.py:110-118` asserts the exact old weather field set; `:230` asserts the exact old geocode field set; `test_provider_errors.py:322,336,346` calls `_fetch_weather(session, 30.0, -84.0)`; `test_weather_service.py:83-84` asserts `_build_hourly_forecast({}) == []`.

- **Severity:** Minor  
  **Location:** `phases/01-shared-hourly.md:63-64`, `phases/03-alerts.md:58-64`, `mcp_weather/features/geocoding/instructions.md:15-20`  
  **Wrong:** Phase 1.4 verification and R9 require geocoding instructions to document `request_id`, but no task action assigns editing `mcp_weather/features/geocoding/instructions.md`; phase 3.4 only updates hourly/daily/server/service-description instructions.  
  **Evidence:** `phases/01-shared-hourly.md:63-64` says “Verify: ... geocoding instructions document `request_id`”; the current file lists only `location`, `country`, `coordinates`, `timezone` (`geocoding/instructions.md:15-20`), and `phases/03-alerts.md:58-64` names only alerts/hourly/daily/server instructions.

- **Severity:** Minor  
  **Location:** `plan.md:179` (R9), `phases/04-docs-release.md:28-29`, `tests/test_docs.py:6-23`  
  **Wrong:** R9 requires `tests/test_docs.py` to assert stale patterns including module READMEs and compose version refs, but phase 4.1 only asks for `rg` stale-pattern checks; existing `test_docs.py` `LAUNCH_DOCS` omits `mcp_weather/README.md`, `mcp_weather/features/README.md`, `mcp_weather/shared/README.md`, and `compose.yaml`, and only checks `/mcp/`, `Dictionary`, and `MIT`.  
  **Evidence:** `tests/test_docs.py:6-15` lists the launch docs and excludes the module READMEs/compose; `:18-23` contains only the three old assertions.

- **Severity:** Minor  
  **Location:** `phases/03-alerts.md:28-33`, `plan.md:207` (D4), `notes.md:90-92`  
  **Wrong:** Phase 3.1's alert-model task lists coverage `office <- cwa` and `forecast_zone <- forecastZone` but omits the required `county <- county` mapping stated in D4/notes, so model/schema verification can miss a contracted field.  
  **Evidence:** `plan.md:207` requires `county` <- `county`; `notes.md:91-92` lists optional `office`, `forecast_zone`, `county`; `phases/03-alerts.md:28-33` omits `county`.

- **Severity:** Minor  
  **Location:** `phases/01-shared-hourly.md:48-50`, `phases/03-alerts.md:42`, `plan.md:174` (R8), `mcp_weather/weather_service.py:217-221`, `mcp_weather/geocoding_service.py:393-397`, `mcp_weather/features/hourly_weather/tool.py:43-44`, `mcp_weather/features/geocoding/tool.py:56-57`  
  **Wrong:** Tasks explicitly remove raw upstream-body `extra` logging, but existing error logs interpolate arbitrary exception text (`f"...: {e}"`). Sentinel exception messages (existing tests use `SECRET_NETWORK`/`SECRET_RUNTIME`) would still reach logs unless the tasks explicitly require dropping/redacting exception text; R8's “secrets are never logged” guarantee is therefore not tied to an action.  
  **Evidence:** `weather_service.py:218,221` and `geocoding_service.py:394,397` log `{e}`; tool handlers log `{e}` at `hourly_weather/tool.py:44` and `geocoding/tool.py:57`.

- **Severity:** Minor  
  **Location:** `plan.md:93-95` (Terms), `plan.md:195` (D1), `mcp_weather/shared/models.py:61-67`, `mcp_weather/location_data.py:29-40`, `docs/decision-log.md:7`  
  **Wrong:** The plan claims complete `LocationData` records validate through `LocationInfo` before cache reads/writes, but `LocationInfo.timezone` is only `str`; invalid IANA timezone strings pass validation and are forwarded to Open-Meteo/`ZoneInfo`. Only missing/`"auto"` handling is specified, so malformed cached timezones can still poison requests rather than fail validation/fallback.  
  **Evidence:** `LocationInfo` defines `timezone: str = Field(default="UTC")` (`shared/models.py:67`); `LocationData` validates only through that model (`location_data.py:29-40`); D1 validates only the Open-Meteo response timezone (`plan.md:195`).

- **Severity:** Minor  
  **Location:** `plan.md:219` (D7), `plan.md:105` (Terms), `plan.md:249-251`, `docs/adrs/0002-typed-tool-outputs-and-structured-errors.md` Decision/Consequences  
  **Wrong:** The alert behavior deliberately contradicts in-force ADR-0002 (“raise `ToolError` with fixed safe messages and `from None`”; “Adding a provider failure branch requires using the fixed service-unavailable messages”). The plan records a decision-log qualification during phase 3 and leaves ADR review/superseding ADR to close while `adr_review` is null and Open questions is None; the ADR rules require a superseding ADR for a changed decision, so the plan does not resolve the in-force contradiction before implementation/ship.  
  **Evidence:** `plan.md:219`: “alert provider failure/malformed/oversized/coverage failure -> typed `unavailable` ... Record ADR-0002 departure ... at close, ADR review decides a superseding ADR”; `plan.md:249-251`: “Open questions - None.”

- **Severity:** Minor  
  **Location:** `phases/03-alerts.md:51`, `plan.md:174` (R8), `notes.md:158-160` (D4)  
  **Wrong:** “request_id in success results only” is ambiguous against D4/R8: `WeatherAlertsResponse` includes `request_id` for every typed status, but “success results only” could mean only `status: "success"` and exclude typed `unavailable`/`unsupported` responses. The contract should state that all typed alert results (non-error MCP results) carry `request_id`, while only kit error envelopes omit it.  
  **Evidence:** D4 lists `request_id` on `WeatherAlertsResponse`; R8 says all four successful results carry it and error envelopes omit it; phase 3.3 says `request_id in success results only`.

## Nit

- **Severity:** Nit  
  **Location:** `plan.md:223`, `mcp_weather/__init__.py:18-23` — pin the default `nws_user_agent` derivation to the existing `importlib.metadata.version`/`PackageNotFoundError` fallback pattern (or shared version helper) rather than an unspecified import path in `config.py:1-13`.