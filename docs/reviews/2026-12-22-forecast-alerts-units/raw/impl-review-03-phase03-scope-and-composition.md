# Scope review — phase 03 (forecast-alerts-units)

Implementation matches R5–R8 on normal paths; no blocker. Findings are mostly verification at a smaller scope than promised, plus a few minor contract-strictness details.

### Finding 1 — Major: Overall 15s NWS deadline is tested only per request, not as one shared budget
- **Location**: `tests/test_weather_alerts_service.py:723-742`; implementation `mcp_weather/weather_alerts_service.py:309`.
- **Requirement/decision**: R7, D2, phase task 3.2 (“one overall 15s deadline”).
- **Failure scenario**: With `NWS_OVERALL_DEADLINE_SECONDS` monkeypatched to `0.05`, points responds after `0.03s` and alerts after `0.03s`. The known-correct result is `unavailable` with `coverage.supported == true` because the shared 0.06s exceeds 0.05s. A regression that creates `asyncio.timeout` per request (or per `_nws_json` call) would return `success` here while every existing test still passes, since each existing case delays only one response by `0.2s`. The current single `async with asyncio.timeout(...)` is correct, but the promised shared-budget property is unverified; per-request resetting could let one alert call take up to ~20s (two 10s per-request caps) instead of 15s.
- **Evidence**: `test_nws_overall_deadline_returns_unavailable` has one slow response per session at lines 725-736; no test has both requests individually under the deadline.
- **How to expose**: Add a cumulative case with points delay `0.03`, alerts delay `0.03`, patched deadline `0.05`; assert `unavailable`, `alerts is None`, `coverage.supported is True`.

### Finding 2 — Minor: Service mapping tests do not verify preservation of several R6 fields
- **Location**: `tests/test_weather_alerts_service.py:261-366`; mapping `mcp_weather/weather_alerts_service.py:153-182`; contract sample `tests/test_contract.py:134-157`.
- **Requirement/decision**: R6 (official fields preserved), D4, task 3.1.
- **Failure scenario**: A regression swapping `sent`/`effective`, mapping `headline` from the wrong key, normalizing `severity`/`urgency` (e.g., `.title()`), or dropping `certainty`/`status` would still pass the service success, sorting, and schema tests. The success test asserts `id`, `source_id`, `source_url`, times (`onset`/`ends`/`expires`), `description`, `instruction`, `area_desc`, `message_type`, and `sender_name`, but never asserts `event`, `severity`, `urgency`, `certainty`, `headline`, `status`, `sent`, or `effective`; the contract schema test constructs `sample_alert` manually.
- **Evidence**: Assertions at `tests/test_weather_alerts_service.py:345-364` omit those fields; sorting test asserts only IDs/order and tie `event`.
- **How to expose**: In the success mapping test, assert the full mapped `WeatherAlert` (or each remaining field) equals the fixture `properties` values.

### Finding 3 — Minor: Literal `"unknown"` classification sort branch is untested
- **Location**: `tests/test_weather_alerts_service.py:405-438`; implementation `mcp_weather/weather_alerts_service.py:130-138`.
- **Requirement/decision**: R6 sort key: missing/null/empty/`"unknown"` casefold -> `(4, "")`; `"Unknown"` is a real NWS severity/urgency value.
- **Failure scenario**: If the `normalized in ("", "unknown")` branch is removed or typoed, provider `"Unknown"` sorts as `(5, "unknown")` after known values and other unknown variants. Existing sorting fixtures use only `None` and `""`, so the order assertions continue to pass.
- **Evidence**: Fixture lines 409-415 cover `severity=None`, `severity=""`, and `urgency=None`; no literal `"unknown"`/`"Unknown"`/`"UNKNOWN"`.
- **How to expose**: Add a feature with `severity="UNKNOWN"` (or `"Unknown"`) and assert it ranks alongside the `(4, "")` group, before `"Special"`.

### Finding 4 — Minor: Tool logger sentinel/extra sanitization is not asserted
- **Location**: `tests/test_weather_alerts_service.py:834-863`; `tests/test_contract.py:1051-1074`; tool logging `mcp_weather/features/weather_alerts/tool.py:61-70`.
- **Requirement/decision**: R8, D5, task 3.2 (“logs never contain raw upstream bodies, secret content, or unfiltered exception text”; tests inspect `caplog.records`/extra values).
- **Failure scenario**: If the tool’s `except Exception as exc` logged `str(exc)` or a raw response, a call with `RuntimeError("SECRET_RUNTIME")` would leak into tool logs. The service sanitizer test filters only `r.name == "mcp_weather.weather_alerts_service"`; the contract tool test checks only `request_id`; `test_unexpected_exception_generic_message` checks only the response message.
- **Evidence**: Line 847 filters the service logger; contract test lines 1061-1072 assert only `getattr(record, "request_id", None)`.
- **How to expose**: Invoke `get_weather_alerts` with `alerts_error=RuntimeError("SECRET_RUNTIME")`, capture tool logger records, and assert the sentinel is absent from `getMessage()` and `record.__dict__`.

### Finding 5 — Minor: Malformed geocoding error propagation through the alerts service is untested
- **Location**: `tests/test_weather_alerts_service.py:866-871`; `tests/test_contract.py:243-250, 819-825`.
- **Requirement/decision**: R5, D7, and alert instructions (“Malformed geocoding data and unexpected exceptions remain `internal_error`”; geocoding failures happen before any NWS call).
- **Failure scenario**: If geocoding were moved inside the service’s NWS `try/except`, `MalformedProviderPayloadError` (which is in the caught tuple) would become typed `unavailable` instead of `internal_error`. The existing service test uses only `RuntimeError`, which is not in the caught tuple, so it still passes; the contract test replaces the entire `alerts_service.get_weather_alerts` method and never exercises the real service boundary.
- **Evidence**: Line 868 uses `RuntimeError("SECRET_RUNTIME")`; `build_app` at `tests/test_contract.py:257` monkeypatches `get_weather_alerts`.
- **How to expose**: Add `make_service(geocode_error=MalformedProviderPayloadError("bad"))`; assert the error propagates and NWS session calls remain zero (optionally verify tool mapping to `internal_error`).

### Nits
- `tests/test_weather_alerts_service.py:596-612` — Fixture uses `America/New_York` for both `/points` and the geocoded location, so the alerts-failure path cannot detect a regression using `fallback_timezone` instead of the resolved points timezone (`weather_alerts_service.py:413`); use distinct timezones to test the Terms precedence on failure.
- `mcp_weather/weather_alerts_service.py:130-138` — Sort-key helper strips whitespace before casefold, so `" Severe "` ranks as known Severe `(1, "")` and `" unknown "` as unknown `(4, "")`, whereas R6 defines keys from missing/null/empty/`"unknown"` casefold else `(5, casefold)`; output originals are preserved, so this is subtle ordering drift.
- `mcp_weather/features/weather_alerts/models.py:29-33` — `AlertCoverage.scope` is a plain `str` with a default rather than a fixed value; `AlertCoverage(supported=True, scope="other")` is accepted and the output schema does not constrain it, while task 3.1 promises fixed `provider`/`scope` values (`provider` is a Literal). Low impact because the service always uses the default.
- `mcp_weather/shared/http_utils.py:24-26` / `tests/test_weather_alerts_service.py:696-720` — Cap tests cover `CAP_BYTES - 1` and `CAP_BYTES + 1` but not exactly `CAP_BYTES`; a `total >= max_bytes` regression would reject a payload exactly 2 MiB and still pass, while R6 says only *over* 2 MiB is `unavailable`.
- `tests/test_weather_alerts_service.py:699-705` — Alert tests monkeypatch `geocode_location`, so the “one fresh geocoding upstream request” part of the three-request accounting (D8/task 3.2) is verified only at the service-method boundary, not as an HTTP request; a retry added inside geocoding would leave alert tests unchanged.
