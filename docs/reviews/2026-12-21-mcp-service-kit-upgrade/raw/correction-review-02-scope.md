Pinned revision `eecc17e`; reviewed only `e8d3391..eecc17e`. Affected tests (`test_provider_errors.py`, `test_cache.py`, `test_contract.py`) pass (51 tests); `ruff check` and format checks pass on changed Python files.

## Findings

No Blocker or Major findings.

### Minor — Lax `Coordinates` validation still accepts some malformed records as valid cache hits

- **Location:** `mcp_weather/location_data.py:29-34`, `mcp_weather/shared/models.py:46-47` (`Coordinates`), `tests/test_provider_errors.py:130-162,218-242`
- **Requirement/Decision:** R5/R7, D4/ADR-0002; decision-log claim "prevents malformed cache poisoning".
- **Scenario:** A poisoned cache entry `{"latitude": true, "longitude": 2.35, "name": "Paris", "country": "France", "timezone": "Europe/Paris"}` or a fresh provider result `{"latitude": "NaN", ...}` passes `LocationInfo`/`Coordinates`, because Pydantic coerces `True` to `1.0` and `"NaN"` to `nan`. `LocationData.from_dict` returns it as a cache hit, and `geocode_location` caches the provider result. The tool then returns a false or non-finite coordinate instead of rejecting the record and evicting/re-geocoding.
- **Evidence:** `Coordinates.latitude`/`longitude` are plain `float` fields with no finite or strict bounds. I verified `LocationData(latitude=True, longitude=2.35, name="Paris")` succeeds with latitude `1.0`, and `LocationData(latitude="NaN", longitude=2.35, name="Paris")` succeeds with `nan`; `jsonschema` accepts `nan` as a `number`. The malformed cache/provider parametrizations cover only `None` and missing fields.
- **How to expose:** Add `{"latitude": True, ...}` and `{"latitude": "NaN", ...}` to the malformed cache and provider-result parametrizations, then reject them (e.g., finite/strict bounds in shared `Coordinates` or explicit checks in `LocationData`).

### Minor — Phase 02 task 2.3 verify promises tool-level timeout code/message tests that do not exist

- **Location:** `docs/plans/2026-12-21-mcp-service-kit-upgrade/phases/02-typed-tool-contracts.md:46-51`; tests `tests/test_provider_errors.py:68-78,110-120`, `tests/test_contract.py:233-262`
- **Requirement/Decision:** R6, D4.
- **Scenario:** The updated Verify text says "focused tests call both tools with invalid input and failing upstream paths, including timeouts, and assert codes/messages." Timeout tests call `_fetch_weather` and `geocode_location` directly and assert only `ToolError` text/`__cause__`; wire tests pass a prebuilt `ToolError`, never a timeout through the tool stack. A reader/approver relying on this text believes a tool-level timeout wire test exists; an implementer following it literally could add a handler-level timeout catch, contrary to D4's provider-only mapping.
- **Evidence:** No `TimeoutError` reaches `build_app`/`call_tool` paths; `test_upstream_tool_errors_for_both_tools` (`tests/test_contract.py:233-262`) injects `ToolError` directly. Provider timeout tests are at `tests/test_provider_errors.py:68-78,110-120`.
- **How to expose:** Either route a fake session raising `TimeoutError` through the real service in a contract app and assert wire `tool_error` plus fixed message, or reword task 2.3's Verify to state provider-level timeout tests plus wire tests for causeless `ToolError`.

## Nits

- **Nit:** Timeout parametrization dropped `ServerTimeoutError` (`tests/test_provider_errors.py:68,110`) while `plan.md:180-181` and `notes.md:88-89` promise "including aiohttp timeout subclasses"; acceptable because installed `ServerTimeoutError`/`ConnectionTimeoutError`/`SocketTimeoutError` all inherit `ClientError` and `TimeoutError`, and both branches remain covered.
- **Nit:** `LocationData.from_dict` replaces a malformed `cached_at` with `datetime.now()` before the new cached_at type check (`mcp_weather/location_data.py:27-28,56-61`), so `"cached_at": "garbage"` is a cache hit rather than an evicted record; harmless because `cached_at` is unused, but "malformed cached records are evicted" overstates it.
- **Nit:** `if cached:` (`mcp_weather/geocoding_service.py:426`) never evicts falsy malformed entries (`{}`, `[]`, `0`, `""`), so a re-geocoding failure leaves them in the cache; marginal because only `to_dict()` output is normally written.
- **Nit:** `docs/decision-log.md:7` cites "External review F1/F2", but `docs/plans/2026-12-21-mcp-service-kit-upgrade/reviews.md:11-12` F1/F2 are earlier design-review findings, not the timeout/malformed-cache corrections.
- **Nit:** Rollout says examples/comments are updated "compose/README only" (`plan.md:248-249`), but Kubernetes READMEs also show `@v0.4.0` pin examples (`examples/kubernetes/manifests/README.md:63`, `examples/kubernetes/manifests/mcp-dynamic/README.md:61`).
- **Nit:** Rollout (`plan.md:243-250`) still does not explicitly state that the `v0.4.0` tag/image do not exist during the pre-tag window, so an operator copying the in-PR `v0.4.0` example before the owner tags gets a missing-ref failure.