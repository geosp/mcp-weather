## Findings

### 1. Major — D4/notes disagree with the new `TimeoutError` classification

- **Location:** `docs/plans/2026-12-21-mcp-service-kit-upgrade/plan.md:180-182` (D4), `notes.md:86-91` (d4); code at `mcp_weather/weather_service.py:217`, `mcp_weather/geocoding_service.py:393`.
- **Requirement/Decision:** R6, D4.
- **Scenario:** A stalled Open-Meteo request reaches `ClientTimeout(total=30)`. On Python 3.11+, aiohttp raises `asyncio.TimeoutError`, which is the builtin `TimeoutError` and is **not** an aiohttp `ClientError`. The code now catches `(ClientError, TimeoutError)` and returns `ToolError("Weather service unavailable") from None` → wire `tool_error` with the fixed message. A reader implementing D4/notes d4 literally catches only `ClientError` and lets non-`ClientError` exceptions propagate, so the same timeout becomes `internal_error` with generic text, contradicting R6's upstream-failure requirement.
- **Evidence:** Plan D4 says providers map “`ClientError`, non-200 responses, and not-found results, while unexpected exceptions propagate to kit normalization for `internal_error`.” `notes.md:90-91` says “Unexpected non-`ClientError` exceptions propagate to kit normalization rather than being converted.” The diff changes the code but neither D4, notes d4, nor the plan's empty Decision log (`plan.md:283-285`; `AGENTS.md:22` requires recording post-approval changes).
- **How to expose:** Compare D4/notes with `weather_service.py:217`/`geocoding_service.py:393` and the new `TimeoutError` cases in `tests/test_provider_errors.py:68-86, 118-136`. Fix by updating D4/notes to name `TimeoutError` as a converted provider failure (and add a dated decision-log line), or by removing the catch if `internal_error` is intended.

### 2. Minor — Malformed upstream 200 payloads return `internal_error`, not the R6 service-unavailable `tool_error`

- **Location:** `mcp_weather/location_data.py:27-33`, `mcp_weather/geocoding_service.py:376-398`, `tests/test_provider_errors.py:210-233`, `mcp_weather/features/geocoding/instructions.md:23`, `mcp_weather/features/hourly_weather/instructions.md:56`.
- **Requirement/Decision:** R6, D4, R8.
- **Scenario:** Open-Meteo returns HTTP 200 with a result whose `country` or `name` is `null` (or `latitude` is `null`). `LocationData` raises `TypeError`/pydantic `ValidationError`; `geocode_location` re-raises it as an unexpected exception, so the wire response is `internal_error` with generic text rather than `tool_error` with `"Geocoding service unavailable"`. R6 says an upstream Open-Meteo failure yields `tool_error` and the fixed service-unavailable message; both feature instruction files say provider failures raise `ToolError("… unavailable")`.
- **Evidence:** The new test intentionally asserts `not isinstance(excinfo.value, ToolError)` and only checks the provider call, not the wire envelope. This is defensible if D4 treats malformed payloads as “unexpected” rather than handled provider failures, but R6/instructions are broader and the classification is now baked into a test. Existing wire tests only cover monkeypatched `ToolError`s (`tests/test_contract.py:233-262`).
- **How to expose:** Add a wire-level test with `FakeSession(FakeResponse(status=200, payload={"results": [{"latitude": 48.85, "longitude": 2.35, "name": "Paris", "country": None, "timezone": "Europe/Paris"}]}))`; observe `internal_error` and reconcile with R6/instructions or map malformed provider records to the fixed unavailable `ToolError`.

### 3. Minor — Cache-eviction test does not verify deletion

- **Location:** `tests/test_provider_errors.py:180-207`; `mcp_weather/geocoding_service.py:426-434` (delete at `:431`).
- **Requirement/Decision:** R7/D6 cache behavior.
- **Scenario:** If `await self.cache.delete(cache_key)` were removed, `test_malformed_cache_entry_is_evicted_and_regeocoded` would still pass: `fake_geocode` succeeds and the subsequent `cache.put("paris", ...)` overwrites the malformed entry. The test only observes the overwritten final value, not eviction. If re-geocoding fails, a regression that drops deletion leaves the malformed entry cached (the next call will still log and retry).
- **Evidence:** The test stubs `geocode_location` to always succeed and only asserts `await store.get("paris") == new_record`; it never spies on `delete` or checks cache state after a failed re-geocode.
- **How to expose:** Make `fake_geocode` raise and assert `await store.get("paris") is None` after `get_location_coordinates` raises, or wrap/spy the cache’s `delete` method to assert `"paris"` was evicted.

### 4. Minor — `LocationData` reimplements `LocationInfo` field validation manually

- **Location:** `mcp_weather/location_data.py:27-33`; `mcp_weather/shared/models.py:54-60`.
- **Requirement/Decision:** D3 (shared `LocationInfo` component), R5/R7 (canonical models and cache compatibility).
- **Scenario:** The correction reuses `Coordinates`, but re-checks `name`/`country`/`timezone` with three `isinstance` calls instead of sharing a validation model with `LocationInfo`. If `LocationInfo` later gains a constraint (for example, rejecting empty `name`/`timezone`), `LocationData` will still accept a cached/provider record; `get_location_coordinates` returns it as a cache hit, and `GeocodingResponse`/`WeatherResponse` construction then raises `ValidationError` → `internal_error` instead of evicting the cache entry and re-geocoding.
- **Evidence:** Manual checks at `location_data.py:28-33` duplicate the `name`/`country`/`timezone` fields of `LocationInfo` (`shared/models.py:57-60`). Today they happen to match, so current null/type tests pass.
- **How to expose:** Add a consistency test asserting `LocationData` and `LocationInfo` accept/reject the same record, or derive `LocationData` validation from a shared pydantic record model.

## Nits

- `mcp_weather/location_data.py:27-40,50` — `cached_at` is not type-checked; `LocationData(..., cached_at="2024-01-01")` constructs and then `to_dict()` raises `AttributeError`, though normal service/cache paths pass `datetime`/`None`, so low impact.
- `mcp_weather/location_data.py:56-61` — a malformed `cached_at` is silently replaced with `datetime.now()` and treated as a cache hit rather than evicting; harmless while `cached_at` is informational only, but inconsistent with the new malformed-record eviction story.
- `mcp_weather/location_data.py:27`, `mcp_weather/shared/models.py:43-51` — `Coordinates` is lax pydantic: `LocationData(latitude=True, longitude=float("nan"), ...)` is accepted; no plan constraint requires bounds or finite checks, and the old coordinate check had the same gap.
- `mcp_weather/geocoding_service.py:224-398` and `weather_service.py:200-218` — the `TimeoutError` catch spans response parsing, filtering, and `LocationData` construction, not just network I/O; a future non-network `TimeoutError` there would be mislabeled service unavailable, though no such path exists today.
- `tests/test_provider_errors.py:68-136` — timeout behavior is tested only at provider level; the wire tests prove a causeless `ToolError` becomes `tool_error` and the installed kit ignores `__context__`, so composition holds, but no end-to-end wire test feeds a real provider timeout through the kit envelope.
- `docs/plans/2026-12-21-mcp-service-kit-upgrade/plan.md:240` — the PR #4 number/claim cannot be verified from repository history (PR #5/#6 stacking matches the commit graph, but no PR #4 ref or merge commit exists locally); acceptable if PR #4 is open on GitHub.