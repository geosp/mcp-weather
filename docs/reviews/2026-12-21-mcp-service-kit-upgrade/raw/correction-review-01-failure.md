## Review of correction diff `ba98ac5..bed5fe7`

No Blocker found; the timeout classification and malformed-provider-result rejection are implemented correctly in the current code. Two Major findings:

### Major

1. **Cache eviction test does not detect regression of cache deletion**
   - **Location:** `tests/test_provider_errors.py:180-207`; `mcp_weather/geocoding_service.py:426-441`
   - **Contract/decision:** R7, D6, IR2-6 (malformed cache entries evicted and re-geocoded)
   - **Failure scenario:** Remove `await self.cache.delete(cache_key)` at `mcp_weather/geocoding_service.py:431`. In the test, the malformed entry is read, the `from_dict` failure is caught, then `fake_geocode` succeeds and `await self.cache.put(cache_key, ...)` at line 441 overwrites `"paris"` with valid data. All assertions still pass. The deletion is therefore unverified. If that line regresses and re-geocoding fails (e.g. `TimeoutError` → `ToolError("Geocoding service unavailable")` at lines 438-441), the malformed cache entry remains in the store; every subsequent call re-reads and logs it, and the corrupted entry is not evicted.
   - **Evidence:** `test_malformed_cache_entry_is_evicted_and_regeocoded` only checks the final cache value after a successful overwrite (`tests/test_provider_errors.py:201-207`). Nothing tests the failed-re-geocode state.
   - **How to expose:** Add a test that seeds a malformed entry, monkeypatches `geocode_location` to raise `ToolError("Geocoding service unavailable")` (or `TimeoutError`), asserts the exception propagates, and asserts `await store.get("paris") is None`. That fails if the `delete` is removed.

2. **Plan D4 / notes d4 / decision log were not updated for the new timeout classification**
   - **Location:** `docs/plans/2026-12-21-mcp-service-kit-upgrade/plan.md:176-186`, `notes.md:86-93`, `plan.md:283-285`, `docs/decision-log.md`; phase 02 task 2.3 at `phases/02-typed-tool-contracts.md:43-49`
   - **Contract/decision:** D4, R6, `AGENTS.md:22` (record changes to constraints/interfaces in the decision log)
   - **Failure scenario:** The correction adds `TimeoutError` to the handled provider branches in `weather_service.py:217` and `geocoding_service.py:393`, changing timeouts from “unexpected exception → kit normalization `internal_error`” to `ToolError("... unavailable")` with `from None` → `tool_error`. D4 still says providers map only "`ClientError`, non-200 responses, and not-found results, while unexpected exceptions propagate to kit normalization for `internal_error`", and notes d4 says "Unexpected non-ClientError exceptions propagate to kit normalization rather than being converted" (`notes.md:90-91`). A reader implementing or approving from D4/notes would omit the timeout catch, returning `internal_error` (or a FastMCP-wrapped timeout `ToolError` whose message may not be the fixed safe text), contradicting R6. The plan's own decision log remains empty and no dated entry was added for the timeout classification or the new `LocationData` constructor validation.
   - **Evidence:** `plan.md:180-182` is unchanged by this diff; `notes.md:86-93` is unchanged; `plan.md:285` is still the placeholder comment. The diff edits only Rollout in `plan.md`.
   - **How to expose:** Update D4, notes d4, and phase 02 task 2.3 to include `TimeoutError` among handled provider failures, and add a dated decision-log entry for the post-approval changes.

### Minor

3. **New `LocationData` validation accepts non-finite and boolean coordinates**
   - **Location:** `mcp_weather/location_data.py:27-33`; `mcp_weather/shared/models.py:43-51`; tests `tests/test_provider_errors.py:146-178`, `210-233`
   - **Contract/decision:** R5, D4, ADR-0002 (“no invalid data persisted”)
   - **Failure scenario:** The new validation delegates latitude/longitude to Pydantic `Coordinates`, whose plain `float` fields accept `bool` (`latitude: true` coerces to `1.0`) and non-finite values such as `"NaN"`/`Inf` by default. A poisoned cache entry `{"latitude": true, "longitude": 2.35, "name": "Paris", "country": "France", "timezone": "Europe/Paris"}` passes validation and is returned as a cache hit with latitude `1.0`; similarly a provider result with `"latitude": "NaN"` is accepted and cached. The new tests only cover `None`/missing/missing-name cases.
   - **Evidence:** `Coordinates` has no `allow_inf_nan=False` or bounds (`shared/models.py:46-47`); `LocationData.__init__` only constructs it (`location_data.py:27`). I verified `Coordinates(latitude=True, longitude=1)` is accepted as `1.0` and `Coordinates(latitude=float("nan"), ...)` is accepted.
   - **How to expose:** Add malformed cases such as `{"latitude": True, ...}` and `{"latitude": "NaN", ...}` to the cache/provider tests and reject them in validation (or explicitly document why they are acceptable).

### Nits

- `tests/test_provider_errors.py:73,123`: `ServerTimeoutError` already inherits both `ClientError` and `TimeoutError`, so those parametrized cases would pass even before the timeout fix; only the bare `TimeoutError` cases at lines 72 and 122 guard the new branch. No risk because the bare cases are present, but the parametrization overstates coverage.
- `mcp_weather/location_data.py:27-33`: The new constructor validates coordinates and string fields but not `cached_at`; `LocationData(..., cached_at="2024-01-01")` still constructs and later fails in `to_dict()` with `AttributeError: 'str' object has no attribute 'isoformat'`. Normal provider/cache paths pass `None` or a `datetime`, so this is low impact.
- `mcp_weather/geocoding_service.py:201-202`, `416-418`: The docstrings still say provider validation raises `ToolError`/`ValueError`, while malformed provider records now propagate `TypeError`/`pydantic.ValidationError` from `LocationData`; callers relying on the docstring may not handle the new exception classes.
- `mcp_weather/weather_service.py:217` and `mcp_weather/geocoding_service.py:393`: The `TimeoutError` catch covers the entire try block including response parsing, filtering, and `LocationData` construction; a future non-network `TimeoutError` in that processing would be classified as service unavailable. Currently no such path exists.

**Checks confirmed:** The timeout tests at `tests/test_provider_errors.py:68-86` and `118-136` would fail if either `TimeoutError` catch were reverted, if `from None` were removed, or if the message leaked exception text. The malformed-provider-result test at lines 210-233 would fail if `LocationData` validation were removed or if malformed provider data were cached before raising.