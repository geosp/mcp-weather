**Major**

- **`phases/01-shared-hourly.md:41,44` (also `plan.md:212`, `notes.md:10,42`)** — Task 1.3 specifies `forecast_hours=hours+1`, then `forecast_hours=hours+2`; D1/notes mechanics pin `hours+2`, while the notes live-probe paragraph still says `hours+1`. The `+1` leftover can under-fetch at fractional/DST boundaries (round-5 J7). Keep only `hours+2`.
- **`plan.md:232,236` / `phases/01-shared-hourly.md:45-46`** — Moving `await resp.json()` outside the `(ClientError, TimeoutError)` mapping also moves body-read `TimeoutError` and `ClientPayloadError(ClientError)` to unexpected `internal_error`. This contradicts the decision log/ADR-0002 requirement that provider timeouts/`ClientError` map to fixed service-unavailable `ToolError`; only `ContentTypeError`/JSON decode errors are malformed-payload cases. `ContentTypeError` itself subclasses `ClientError` (`aiohttp/client_exceptions.py:65,144,297`), so narrow exception handling is required.

**Minor**

- **`plan.md:224` (D4)** — The "authoritative" schema inventory still leaves types/nullability implicit for `WindData.gust_speed` and new `HourlyForecast`/`DailyForecast`/`WeatherAlert` fields; pin them to prevent schema drift.
- **`plan.md:264`** — Egress/load guidance counts up to two uncached NWS requests but omits the fresh Open-Meteo geocoding call required by R5/D2 cache bypass; an alert call can make three upstream requests.
- **`phases/03-alerts.md:41`** — Says qualify "the earlier project row" singular; D7 and phase 4.1 require qualifying both earlier provider rows in `docs/decision-log.md`.
- **`plan.md:100-103` / `tests/test_outbound_guard.py:7-14`** — Plan claims unpatched imports are caught, but the guard is a hardcoded three-module parametrization; no scan or coverage assertion is tasked, so future `ClientSession` bindings can bypass it.
- **`plan.md:216,236` / `phases/03-alerts.md:36`** — The 2 MiB NWS cap has no specified streaming or `Content-Length` enforcement; reading `resp.json()` or the full body before checking size can buffer oversized bodies unbounded.