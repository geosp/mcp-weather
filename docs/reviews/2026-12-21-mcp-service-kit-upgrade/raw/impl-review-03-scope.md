## Scope review — Phase 03 (`7ce43d3..554e100`)

No Blocker or Major findings. Scope mechanisms checked: outbound guard lifecycle/targets, memory/none cache creation and serialization, cache limit/window behavior, config/env wiring, version metadata, docs/client scope.

### Findings

1. **Minor — Documented cache expiry window has no implementing mechanism or test**
   - Location: mcp_weather/features/hourly_weather/instructions.md:70, README.md:389, geocoding_service.py:421-446, location_data.py:41-62, tests/test_cache.py:32-60.
   - Scenario: instructions promise 30-day cache; get_location_coordinates never compares cached_at; memory entries persist until eviction; legacy entries missing cached_at get now on every read. Expose by seeding 31-day-old cached entry and calling get_location_coordinates; currently returns hit.
2. **Minor — Memory cache limit/namespace wiring from `_create_cache()` unverified**
   - Location: tests/test_cache.py:13-22, server.py:82-85, config.py:30-32.
   - Scenario: dropping max_entries_per_collection/namespace still passes `isinstance`. Expose with CacheConfig(max_entries=1), create via _create_cache, insert two locations, assert bounded membership.
3. **Minor — Guard assertion can be swallowed by production error normalization**
   - Location: tests/conftest.py:20-27, geocoding_service.py:397-399, geocoding/tool.py:52-56.
   - Scenario: unstubbed wire geocode path raises AssertionError (Exception), handler re-raises, kit turns into internal_error; test expecting internal_error passes instead of guard failing. Expose by wire call without stub; make guard raise BaseException-derived sentinel.
4. **Nit — Guard self-test covers only geocoding tool binding**; parametrize over all three targets.
5. **Nit — Legacy cache dict tested only at serialization scope, not geocoding cache-hit read path.**
6. **Nit — Example/quickstart docs cover launch flags but not every R8 topic (eager/dynamic, typed outputs, structured errors).**
