# Focused implementation review round 2 — phase 03 (scope lens)

**Focused range:** `b3d9b2024600c6fedfe2055be1bdad3c6c399e03..7fd44468ff1e061419e9f32fb7dd0b6e8c950a61` (whole phase `16e75d2..b3d9b20` used as context).  
**Checks run:** full offline suite, `343 passed`.  
**Verdict:** No Blocker or Major in the focused range. Most round-1 fixes land, but two round-1 scope gaps are only partially closed.

## Findings

### Minor — Alerts-failure timezone-precedence test targets the non-exception path, not the exception branch

- **Location:** `tests/test_weather_alerts_service.py:915-928`; implementation `mcp_weather/weather_alerts_service.py:342-356,406-427`.
- **Requirement/decision:** R5, Terms “Coverage” timezone precedence (`timezone: str | None` resolved in order: valid `/points` `properties.timeZone`, valid location IANA, else null), D2; round-1 scope nit.
- **Failure scenario:** Geocoded location has timezone `"auto"` (fallback `None`); `/points` returns 200 with `timeZone: "America/Chicago"`; `/alerts/active` then fails with a `TimeoutError`, `ClientError`, malformed body, or oversized body. This enters the `except` block at `weather_alerts_service.py:406`. Correct result is `status="unavailable"`, `coverage.supported=true`, `timezone="America/Chicago"`. If line 420 regresses to `timezone = fallback_timezone` instead of `resolved_timezone if phase == "alerts"`, the response returns `timezone=null`; every current test still passes.
- **Evidence:** The new `test_alerts_failure_keeps_resolved_points_timezone` uses `FakeNWSResponse(status=500)`, which is handled by the non-200 alerts branch at `weather_alerts_service.py:342-356`, never reaching the exception handler at `406-420`. `test_alerts_endpoint_failures_return_unavailable_with_supported_true` (`tests/test_weather_alerts_service.py:655-683`) does exercise the exception path (including `TimeoutError`, `ClientError`, malformed JSON, and oversize), but uses the default location `America/New_York` and default points `America/New_York`, so `resolved_timezone` and `fallback_timezone` are indistinguishable.
- **How to expose:** Extend `test_alerts_failure_keeps_resolved_points_timezone` (or parametrize it) with `geocode_result=make_location(timezone="auto")`, `points_feature(time_zone="America/Chicago")`, and second response `TimeoutError("...")` / `FakeNWSResponse(raw=b"{bad")` / `OversizeContent(CAP_BYTES + 1)`; assert `status == "unavailable"`, `coverage.supported is True`, and `timezone == "America/Chicago"`.

### Minor — Sorting fixture still cannot distinguish `Expected` or `Future` urgency ranks

- **Location:** `tests/test_weather_alerts_service.py:458-497`; implementation `mcp_weather/weather_alerts_service.py:50-55,130-150`.
- **Requirement/decision:** R6 sort key `(sev_key, urg_key, id_casefold, provider_index)` with `urg_key` ranks Immediate/Expected/Future/Past; phase 3.2 “sort deterministically by severity/urgency ranks”; round-1 Finding 3.
- **Failure scenario:** The only `Moderate` alert is `moderate` with `urgency="Expected"`. Because urgency is compared only after severity ties, no other alert shares its severity bucket, so its urgency key is never compared and any urgency mapping produces the same position. Likewise, all `Severe` alerts use `urgency="Future"`, so the `Future` rank is never compared against another urgency within the same severity bucket. Deleting `"expected"` or `"future"` from `_URGENCY_RANKS` (making them fall through to `(5, casefold)`) leaves the assertion list in `test_alert_sorting_known_unknown_case_and_ties` unchanged, so a typo or rank change in those two entries passes all tests.
- **Evidence:** Fixture entries at `tests/test_weather_alerts_service.py:460-470` (`moderate` at line 465 is the sole Moderate/`Expected` alert; `z`/`a`/`B` at 460-462 are all Severe/`future`); key construction at `weather_alerts_service.py:141-150` compares `sev_key` before `urg_key`.
- **How to expose:** Add at least two alerts sharing a severity bucket with different urgency ranks, e.g. `severity="Moderate", urgency="Expected"` and `severity="Moderate", urgency="Future"` (optionally `urgency="Unknown"`), and assert Expected sorts before Future before the unknown urgency. The current fixture verifies `Immediate`/`Past`/missing ordering only inside the `(4, "")` severity bucket.

## Nits

- `tests/test_docs.py:145-165` — the new `warnings`/`severe`/`safety`/`briefing` assertions cover hourly, daily, and server instructions but omit `mcp_weather/features/weather_alerts/instructions.md`; R9 names alert instructions too, so deleting the alert-tool guidance sentence would still pass `test_alert_instructions_document_status_coverage_and_limits` because that test does not assert those terms.
- `tests/test_config.py:61-67` — `test_nws_user_agent_uses_package_version_fallback` only patches `mcp_weather.__version__`; the actual `PackageNotFoundError` fallback in `mcp_weather/__init__.py:20-23` is now under `pragma: no cover` and no longer exercised, so the test name overstates what it pins.
- `mcp_weather/weather_alerts_service.py:155-168` — `_map_alert` now validates `feature.id` only when `properties.id` is absent, so a non-string `feature.id` alongside a valid `properties.id` is silently treated as absent (`source_id` becomes null when `@id` is missing) rather than malformed/`unavailable`; low risk because NWS IDs are strings.
- `mcp_weather/weather_alerts_service.py:130-138` — no sort fixture contains a whitespace-padded classification, so re-adding `.strip()` would pass every test; the current no-strip behavior matches R6 literally, making the untested case only an edge-case ordering drift.
- `tests/test_weather_alerts_service.py:985-1014` — the new three-request HTTP test uses `NullStore`, so by itself it would still see three calls if `use_cache` regressed to `True`; cache-bypass assurance comes only from the separate seeded-`MemoryStore` test at `1040-1055`, whose geocoder is stubbed.
