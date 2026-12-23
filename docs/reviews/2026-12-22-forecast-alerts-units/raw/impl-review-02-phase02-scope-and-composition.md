## Scope review — phase 02 (daily forecasts)

**Verdict:** No Blockers or Majors. Four Minor findings and five Nits. `pytest` (233 passed), `ruff`, and `mypy` all pass.

### Minor

1. **Unit-metadata validation is not in the shared `_fetch_weather` helper promised by the plan**
   - **Location:** `mcp_weather/weather_service.py:291-361`; validation remains in callers at `:639` and `:711`.
   - **Requirement/Decision:** Phase 2 Task 2.2 (`phases/02-daily.md:28-33`) and D6 (`plan.md:233`): one parameterized `_fetch_weather` helper serves hourly and daily for “unit metadata”.
   - **Failure scenario:** A future caller reuses `_fetch_weather` for another forecast path and follows the plan’s understanding that unit validation is part of the helper; a provider returning imperial metadata for a metric request would be relabeled as metric instead of failing `internal_error`. Today both existing callers happen to repeat `validate_provider_units` themselves, so the defect is latent and duplicated validation can drift.
   - **Evidence:** `_fetch_weather` builds params, fetches, decodes, and logs, then returns raw JSON. `get_daily_weather` calls `validate_provider_units` at `weather_service.py:639`; `get_weather` calls it at `:711`.
   - **How to expose:** Call `_fetch_weather(session, ..., days=3)` (and `hours=12`) directly with mismatched `daily_units`/`hourly_units` and assert `MalformedProviderPayloadError`; or move validation into `_fetch_weather`. Existing daily mismatch test `tests/test_weather_service.py:1057-1069` goes through `get_daily_weather`, so it tests the caller, not the helper scope.

2. **The “validates before network” test does not observe the first provider call (geocoding)**
   - **Location:** `tests/test_weather_service.py:1133-1142`; fake geocoding at `:308-324`.
   - **Requirement/Decision:** Phase 2 Task 2.2 error verification; D7 (`plan.md:237`) requires validation errors before provider calls.
   - **Failure scenario:** A refactor moves `_validate_days` below `await geocoding_service.get_location_coordinates(...)`. `get_daily_weather("Tallahassee", days=17)` then performs a geocoding cache/provider lookup before raising `ValueError`, yet the test still passes because the geocoding fake records nothing and `assert session.calls == []` observes only the weather session.
   - **Evidence:** `wire_weather` replaces `get_location_coordinates` with `fake_get_location` (`tests/test_weather_service.py:319-322`) without recording calls; the test asserts only `session.calls`.
   - **How to expose:** Record calls in `fake_get_location` (or a boolean “called” flag) and assert it was not called, alongside `session.calls == []`.

3. **R2 `auto` + unknown country -> metric is not tested**
   - **Location:** `tests/test_weather_service.py:920-970` and `:545-548`; implementation `mcp_weather/shared/units.py:164-178`.
   - **Requirement/Decision:** R2 (`plan.md:137`) and D3 (`plan.md:221`): “non-US/unknown country uses metric”; “else metric (including unknown country)”.
   - **Failure scenario:** If `resolve_unit_system` were changed to return imperial for an empty country or to raise when both `country_code` and `country` are missing, no test fails. Existing tests cover US, legacy US, and France (a known non-US country), but never `country_code=None, country=""`; daily responses for unknown locations could silently use imperial units.
   - **Evidence:** No test calls `resolve_unit_system("auto")` with unknown/empty country; daily tests at `:920-970` cover only US, legacy-US, France metric, and explicit imperial.
   - **How to expose:** Assert `resolve_unit_system("auto") == "metric"` / `resolve_unit_system("auto", None, "") == "metric"` and add a daily call with `LocationData(country="", country_code=None, timezone="UTC")`.

4. **Daily correlation tests cannot detect a missing `request_id` on a log record or a service that fails to reuse the outer ID**
   - **Location:** `tests/test_contract.py:735-754`; `tests/test_weather_service.py:1144-1159`; dynamic test at `tests/test_contract.py:606-626`; fake service at `:169-178`.
   - **Requirement/Decision:** R8 (`plan.md:190`) and D5 (`plan.md:229`): correlated tool/service logs carry the per-call ID, and inner calls reuse the outer ID.
   - **Failure scenario:** (a) A plain `logger.info(...)` added to the daily tool or service emits a record without `request_id`; the tool test uses `assert any(...)`, and the service test filters out records where `request_id is None`, so the record is invisible and both tests pass. (b) If the real `get_daily_weather` service generated a fresh ID instead of reusing the active context, the direct service test would pass (it only checks internal consistency), and contract tests would pass because `build_app` replaces the service with a fake returning `get_request_id()`.
   - **Evidence:** `test_daily_request_id_and_tool_logs:748-754` uses `any`; `test_daily_request_id_and_correlated_logs:1150-1156` filters to records with a non-None `request_id`; `fake_daily_weather:169-178` bypasses the real service; dynamic inner-ID reuse is tested only for hourly (`:606-626`).
   - **How to expose:** Clear `caplog` after constructing the service, call `get_daily_weather`, and assert every remaining `mcp_weather.weather_service` record has `request_id == response.request_id`; assert every daily tool record has the ID (including validation-error paths). Add a `with request_context("outer"):` call to the real service and assert `response.request_id == "outer"` and all service logs carry `"outer"`.

### Nits

- **`mcp_weather/features/daily_weather/tool.py:34` / `models.py:25`:** Uses `StrictInt` where Task 2.3 literally specifies `Annotated[int, Field(ge=1, le=16)]`; this matches hourly and D7/tests requiring bool/string/float rejection, so only the task wording is stale.
- **`mcp_weather/server.py:103`:** Log still says “Registered weather and geocoding tools” after registering daily; harmless stale wording.
- **`tests/test_weather_service.py:1057-1069`:** Daily metadata-mismatch coverage toggles only `temperature_2m_max` and removes `wind_gusts_10m_max`; a missed daily `precipitation_sum`/wind expected-unit entry in `shared/units.py:98-109` or `_SECTION_KEYS["daily"]` (`:98-109`) would not be detected, risking relabeled imperial precipitation/wind.
- **`mcp_weather/weather_service.py:609-614`:** `resolve_unit_system` runs after geocoding, so a direct `WeatherService.get_daily_weather(..., units="kelvin")` performs a geocoding lookup before raising `ValueError`, unlike location/days which fail before network; tool calls reject invalid enums at schema, so only direct-service misuse is affected.
- **`tests/test_weather_service.py:1012-1021`:** Empty `daily.time` is tested only by calling `_build_daily_forecast` directly; the full `get_daily_weather` path (metadata/timezone/offset validation plus response with `daily_forecast: []`) is not exercised at service scope.
