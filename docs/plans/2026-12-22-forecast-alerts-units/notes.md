# Notes · Forecast timing, daily forecasts, alerts, units, and metadata

## D1 · Open-Meteo rolling horizon, timezone, and date evidence

Live probes on 2026-12-22 against `https://api.open-meteo.com/v1/forecast`:

- `forecast_hours=13` with `timezone=America/New_York` and `timeformat=unixtime` at about 10:30
  local returned 13 entries starting at the 10:00 local boundary, through 22:00 local. The first
  two hourly epochs were `1797951600` (10:00 EST) and `1797955200` (11:00 EST); current `time` was
  `1797953400` (10:30 EST). Requesting `hours+1` supplies the current boundary for filtering.
- `timezone=Asia/Kolkata` returned `utc_offset_seconds=19800`,
  `timezone_abbreviation=GMT+5:30`, and current/hourly epochs at local hour boundaries.
- `forecast_days=7` and `forecast_days=16` returned 7 and 16 daily records respectively. With
  `timeformat=unixtime`, `daily.time` values were local-midnight epochs based on the request-time
  fixed offset (for New York, `1797915600` for 2026-12-22); `daily_units.time` was `unixtime`, and
  sunrise/sunset were also epochs. The response includes `utc_offset_seconds`, `timezone`, and
  `timezone_abbreviation`.
- Open-Meteo documents that a requested timezone uses a fixed UTC offset and does not track DST
  transitions within the forecast horizon. Hourly/current instants must be serialized with
  `zoneinfo` so each epoch carries its actual IANA offset. Daily date labels must preserve the
  provider's intended calendar date using the request-time fixed offset; converting daily `time`
  through `zoneinfo` can shift a date when the offset changes. This limitation is documented, not
  “fixed” by client re-aggregation.
- Selected variables are accepted by the API: current (`temperature_2m`, `relative_humidity_2m`,
  `apparent_temperature`, `precipitation`, `weather_code`, `wind_speed_10m`,
  `wind_direction_10m`, `wind_gusts_10m`, `cloud_cover`, `uv_index`, `is_day`, `rain`, `showers`,
  `snowfall`) and hourly (`temperature_2m`, `apparent_temperature`,
  `relative_humidity_2m`, `precipitation_probability`, `precipitation`, `rain`, `showers`,
  `snowfall`, `snow_depth`, `weather_code`, `wind_speed_10m`, `wind_gusts_10m`,
  `wind_direction_10m`, `cloud_cover`, `uv_index`, `is_day`). Current `uv_index` and all listed
  hourly fields returned values in probes; `snow_depth` is hourly-only.
- Daily selected variables: `weather_code`, `temperature_2m_max`, `temperature_2m_min`,
  `apparent_temperature_max`, `apparent_temperature_min`, `precipitation_sum`,
  `precipitation_probability_max`, `wind_speed_10m_max`,
  `wind_gusts_10m_max`, `wind_direction_10m_dominant`, `sunrise`, `sunset`, `uv_index_max`.
- Hourly/current semantics: Open-Meteo temperature is instantaneous at the timestamp; precipitation,
  gusts, UV averages, and precipitation probability may describe the interval ending at the
  timestamp. The first selected timestamp may summarize part of an already elapsed interval; do not
  relabel past-period aggregates as future-period measurements. Document this in instructions.

Implementation mechanics: an injected UTC clock (`Callable[[], datetime]`) supplies `now`; default
`hours=12`. Boundary algorithm: take local offset at `now`; floor local time to the hour (minute/
second/microsecond zero) and convert back to UTC to get the current local-hour boundary; if `now`
is past that boundary, add one absolute hour (3600s) in UTC. This yields the smallest absolute
local-hour instant at or after `now`, handling fractional offsets, spring-forward skips, and
fall-back folds; request `forecast_hours=hours+1`, filter provider epochs `>= boundary`, and keep
the exact requested count (extra epochs ignored). Required core structures: an object response, an
object `current`, and an object `hourly` whose `time` is a list of numeric epochs; missing/non-list/
wrong-type core structures fail as malformed (`internal_error`). Shorter numeric value arrays
produce null at missing indexes; a valid short/empty `hourly.time` list returns fewer/zero future
entries without fabricating. The old test expecting an empty forecast for `{}` becomes a
malformed-provider failure test. Forecast/daily request `timezone=auto` when the cached location
timezone is `"auto"`/missing, validate the Open-Meteo response IANA `timezone` before boundary/
serialization, and treat a missing/unparseable forecast response timezone as `internal_error`.
Alerts resolve response `timezone` from a valid location IANA timezone or `/points`
`properties.timeZone` and keep it nullable when unresolved/unsupported (valid invalid-point
`unsupported` wins without requiring a timezone). Daily core `daily` object and `daily.time` list
have the same malformed-vs-short split (malformed core -> `internal_error`; shorter value arrays ->
null; valid short time -> fewer records without fabrication).

## D2 · NWS alerts evidence and availability mechanics

Live probes on 2026-12-22 against `https://api.weather.gov` with
`User-Agent: mcp-weather-probe/0.0 (...)`, `Accept: application/geo+json`:

- `GET /points/30.4383,-84.2807` returned 200 GeoJSON with `cwa: TAE`, `forecastOffice`,
  `gridId/gridX/gridY`, `timeZone: America/New_York`, `forecastZone` and `county` URLs plus
  `relativeLocation`.
- `GET /alerts/active?point=30.4383,-84.2807` returned 200 `FeatureCollection` with one active
  Flood Watch: `severity: Severe`, `urgency: Future`, `certainty: Possible`, future `onset`,
  `ends` later than `expires`, plus `description`, `instruction`, `senderName`, `web`, and IDs.
  Honolulu returned 200 `FeatureCollection` with zero features; other US points returned active
  alerts.
- International query `48.8566,2.3522` returned 404 Problem Details (`InvalidPoint`, “Data
  Unavailable For Requested Point”) from `/points`; `/alerts/active` returned 400 (`Invalid
  Parameter`, out of bounds). These classify as unsupported geography. The coverage decision is
  point-based, not a country-name check.
- The NWS API documents `User-Agent` as required/expected to identify the application; the
  configured default is `mcp-weather/0.5.0 (https://github.com/geosp/mcp-weather)` with
  `WEATHER_NWS_USER_AGENT` override. `Accept: application/geo+json` produced the GeoJSON response.
- Precedence: invalid location/geocoding failure returns existing `ToolError` before any NWS call.
  For successful geocoding, `/points` 200 valid Feature -> coverage supported; `/points` 400/404
  only with valid NWS Problem Details (`InvalidPoint`/unsupported point) -> `unsupported`; any
  other 400/404 (gateway/proxy/wrong URL/malformed body) or transport/timeout/5xx/malformed ->
  `unavailable`. After supported coverage, `/alerts/active` 200 valid FeatureCollection -> `success`
  with list (empty allowed); transport/timeout/non-200/malformed/oversized (>2 MiB) -> `unavailable`.
  All non-success states return `alerts: null`. `coverage` always has fixed `provider: "NWS"`,
  fixed `scope: "US National Weather Service active alerts by point (county and forecast zones);
  not exhaustive of all official products"`, `supported: bool | null` (true when `/points` verified
  support even if alerts retrieval later fails, false only for valid invalid-point Problem Details,
  null when `/points` could not be verified), and optional `office`<-`cwa`,
  `forecast_zone`<-`forecastZone`, `county`<-`county`. Response `timezone` is nullable and may be
  null for `unsupported` (no `/points` properties) or unresolved; it never changes status.
- Both `/points` and `/alerts/active` receive `User-Agent` and `Accept: application/geo+json`, with
  per-request total/connect timeouts 10s/5s and one overall 15s deadline; response bodies are capped
  at 2 MiB (oversized -> `unavailable`, never truncated). NWS does not carry every official product
  (for example SPC SEL text); the coverage scope is stated in the response/instructions.
- No alert result caching; each call verifies and retrieves fresh data (tests assert repeated calls
  hit the provider and geocoding cache is unchanged). Geocoding cache TTL is independent. Separate
  service/session means alert failure never invalidates forecast retrieval. Legacy cache timezone
  `"auto"` uses `/points` `properties.timeZone`; response timezone is null when unresolved
  (including valid invalid-point `unsupported`), and success does not require a timezone.
- Alert field precedence: `id` <- `properties.id` if non-empty else `feature.id`;
  `source_url`/`source_id` preserve both `web` and `@id`/feature id when present; missing both IDs
  makes the feature malformed -> `unavailable`. Both endpoints use same `User-Agent`/`Accept`,
  per-request 10s/5s, overall 15s, and 2 MiB cap.
## D3 · Unit metadata and display mapping

Verified unit metadata (raw provider values) and canonical display mapping:

| Quantity | Metric provider | Imperial provider | Display metric / imperial |
| --- | --- | --- | --- |
| Temperature/apparent | `°C` | `°F` | `°C` / `°F` |
| Wind speed/gusts | `km/h` | `mp/h` | `km/h` / `mph` |
| Precipitation/rain/showers | `mm` | `inch` | `mm` / `in` |
| Snowfall | `cm` | `inch` | `cm` / `in` |
| Snow depth | `m` | `ft` | `m` / `ft` |
| Humidity/probability/cloud | `%` | `%` | `%` / `%` |
| Direction | `°` | `°` | `°` / `°` |
| UV index | `""` (dimensionless) | `""` | `UV index` / `UV index` |

Request options: metric `temperature_unit=celsius`, `wind_speed_unit=kmh`,
`precipitation_unit=mm`; imperial `temperature_unit=fahrenheit`, `wind_speed_unit=mph`,
`precipitation_unit=inch`. Validate raw provider unit metadata (`°C`/`°F`, `km/h`/`mp/h`,
`mm`/`inch`, `cm`/`inch`, `m`/`ft`) against the requested profile before mapping canonical display
units (`°C`/`°F`, `km/h`/`mph`, `mm`/`in`, `cm`/`in`, `m`/`ft`); provider floats are preserved
without extra rounding, and a mismatch is malformed provider data (`internal_error`), never
relabeled. `auto` is explicit: US (`country_code == "US"`, or normalized legacy country name
"United States"/"United States of America"/"USA") -> imperial, else metric (including unknown
country). `LocationData` gains optional validated `country_code`; legacy entries without it remain
valid and US country name fallback yields imperial. Forecast/daily request `timezone=auto` when
cached timezone is missing/"auto" and resolve the response timezone before boundary/serialization;
alerts use `/points` `timeZone` (nullable when unsupported/unresolved); missing/unparseable forecast
response timezone -> `internal_error`.

## D4 · Additive response/model field inventory

- Shared additions: `UnitChoice = Literal["metric", "imperial", "auto"]`,
  `UnitSystem = Literal["metric", "imperial"]`, `WindDirection(degrees, cardinal)`; existing
  `Measurement`/`WindData` keep fields, with `WindData.gust_speed` optional. `LocationData` adds
  optional `country_code`.
- `WeatherResponse` keeps `location`, `country`, `coordinates`, `timezone`, `current_conditions`,
  `hourly_forecast`, `data_source`; adds `unit_system`, `requested_hours`, `retrieved_at`, `current_age_seconds`, `current_source`, `forecast_source`,
  `request_id`.
- `CurrentConditions` keeps `temperature`, `feels_like`, `humidity`, `precipitation`, `wind`,
  `weather`, `time`; adds `weather_code`, `is_day`, `cloud_cover`, `uv_index`, `rain`, `showers`,
  `snowfall`.
- `HourlyForecast` keeps `time`, `temperature`, `precipitation_probability`, `precipitation`,
  `weather`, `wind_speed`; adds `weather_code`, `feels_like`, `humidity`, `wind_gusts`,
  `wind_direction`, `cloud_cover`, `uv_index`, `rain`, `showers`, `snowfall`, `snow_depth`,
  `is_day`.
- `DailyWeatherResponse` has `location`, `country`, `coordinates`, `timezone`,
  `requested_days`, `unit_system`, `retrieved_at`, `forecast_source`, `data_source`, `request_id`,
  `daily_forecast`; each `DailyForecast` has `date`, `weather`, `weather_code`, `temperature_max`,
  `temperature_min`, `feels_like_max`, `feels_like_min`, `precipitation_probability_max`,
  `precipitation_total`, `wind_speed_max`, `wind_gusts_max`, `wind_direction`, `sunrise`, `sunset`,
  `uv_index_max`.
- `WeatherAlertsResponse` has `location`, `country`, `coordinates`, `timezone: str | null`, `provider`,
  `coverage` (`provider`, `scope`, `supported: bool | None`, optional `office`<-`cwa`, `forecast_zone`<-`forecastZone`, `county`<-`county`), `retrieved_at`, `status`, `alerts`, `request_id`; `WeatherAlert` fields map NWS keys:
  `id`<-`properties.id` else `feature.id`, `event`<-`event`, `severity`<-`severity`, `urgency`<-`urgency`,
  `certainty`<-`certainty`, `headline`<-`headline`, `description`<-`description`,
  `instruction`<-`instruction`, `area_desc`<-`areaDesc`, `status`<-`status`,
  `message_type`<-`messageType`, `sent`<-`sent`, `effective`<-`effective`, `onset`<-`onset`,
  `ends`<-`ends`, `expires`<-`expires`, `sender_name`<-`senderName`, `source_url`<-`web`, `source_id`<-`@id` else feature id; both preserved when present.
  `WeatherAlert` preserves listed fields with `None` when absent. Existing `GeocodingResponse` adds
  `request_id`; error envelopes are unchanged and omit `request_id`. Keep legacy
  `ForecastRequest` unchanged/deprecated (1-7 days) for import compatibility; new
  `DailyWeatherRequest` owns 1-16 days. `CurrentConditions.time` is
  nullable when provider `current.time` is missing (age null); wrong-type time is malformed.
  Missing weather code -> nullable `weather_code: null` and `weather: null`; unknown non-null code
  yields numeric `weather_code` plus `Unknown (<code>)`; missing wind direction -> null fields
  (never `N`). All measurements keep a unit even when value null.

## D5 · Correlation mechanics

The kit exposes no correlation-ID helper or formatter; FastMCP exposes a client-controlled
`request_id` on its context. Minimal implementation: a ContextVar plus middleware returned by
`WeatherMCPServer.create_middleware()`. The outer `call_tool` middleware generates `uuid4().hex`,
enters a context scope for the whole call, logs tool/request ID, and restores it afterward; in
dynamic mode the outer proxy creates the scope and inner tool calls reuse the same ID; direct
service calls create a fallback ID in their own scope so responses/logs share it. Add `request_id`
to all four successful typed responses; kit error envelopes stay unchanged and omit it, while
failure logs still carry the ID. Log helpers include `request_id` in the message and record extra;
remove existing raw upstream-body logging from weather/geocoding/alert providers and existing
hourly/geocoding tool-handler logs; update tool handlers to correlated helpers and never log
secrets. Tests inspect `caplog.records` and all `record.__dict__`/extra values (not only
`caplog.text`) with sentinel upstream bodies to assert absence and presence of returned IDs; two
calls produce different IDs and dynamic inner logs reuse the outer ID.

## D6 · Enriched variables and null handling

Request documented Open-Meteo keys only. Map current/hourly fields to shared models: `wind_speed_10m`
-> existing `wind_speed` and `WindData.gust_speed` for current, `wind_gusts_10m` ->
`wind_gusts`/gust speed, `wind_direction_10m` -> degrees/cardinal via existing formatter,
`apparent_temperature` -> `feels_like`, `relative_humidity_2m` -> `humidity`, `cloud_cover`,
`uv_index` (current and hourly), `weather_code`, `rain`, `showers`, `snowfall`, `snow_depth`
(hourly only; current request omits it), and `is_day` (provider 0/1 -> bool). Add one parameterized
`_fetch_weather` helper in `mcp_weather/weather_service.py` used by hourly and daily so
network-error mapping, malformed 200 decode (`await resp.json()`/`ContentTypeError` handled outside
the network exception block -> `internal_error`), unit metadata validation, and sanitized
correlation logs do not drift; apply the same decode fix in `mcp_weather/geocoding_service.py`. Do not
infer rain/snow/ice from total precipitation/temperature; use provider components. Snow depth is a
distinct depth measurement in provider metadata units (`m`/`ft`), not liquid-equivalent
precipitation. Unknown/missing WMO codes never become clear skies; missing weather/direction/time
values stay null as in D4 (wrong-type time malformed), and unit metadata mismatch is
malformed-provider (`internal_error`), never relabeled.

## D7 · Error taxonomy

- FastMCP signature validation: missing/non-string invalid location arguments, non-integer/out-of-
  range `hours`/`days`, and invalid `units` -> `invalid_arguments`.
- Handler request validation for empty/whitespace/over-100-character `location` -> fixed
  `ToolError("Invalid location")`.
- Geocoding failures -> existing `"Location not found"` /
  `"Geocoding service unavailable"` `tool_error`; forecast provider failures -> existing fixed
  `"Weather service unavailable"` `tool_error` with `from None`; malformed forecast/daily provider
  payloads or unit-metadata mismatch -> `internal_error`.
- Precedence: location/geocoding validation errors keep `tool_error` before any NWS call; only
  successful geocoding reaches `/points` status (valid invalid-point -> `unsupported`; other
  failures -> `unavailable`).
- Malformed 200 response/content-type: decode JSON outside the `(ClientError, TimeoutError)`
  network block in both forecast and geocoding providers so `ContentTypeError`/JSON errors map to
  `internal_error`, tested with fake responses whose `json()` raises; short/empty `hourly.time` is
  valid and returns fewer/zero entries (D1).
- Alert provider timeout/HTTP/network/malformed/oversized(>2 MiB)/coverage failure -> typed
  `WeatherAlertsResponse` with `status: unavailable`, `alerts: null`; only valid NWS
  `InvalidPoint` Problem Details 400/404 -> `status: unsupported`, `alerts: null`; geocoding
  failures keep `tool_error`. Unexpected bugs still normalize to `internal_error`.
- Alert sorting preserves all features and outputs originals: severity ranks case-insensitive
  Extreme=0, Severe=1, Moderate=2, Minor=3, Unknown=4; missing/null/empty/"unknown" variants rank
  Unknown=4; other strings rank after known casefold. Urgency ranks case-insensitive Immediate=0,
  Expected=1, Future=2, Past=3, Unknown=4; missing/null/empty/unknown variants rank Unknown=4;
  other strings rank after known casefold. Sort key is `(severity_rank, urgency_rank, id_missing,
  id_casefold, provider_index)`. Do not filter future onset.
- Deliberately extends ADR-0002 for alert provider failures: record the departure/qualification in
  `docs/decision-log.md` during phase 3 implementation (new row superseding/qualifying the existing
  project row); at close, ADR review decides a superseding ADR for alert availability while
  ADR-0002 remains for other providers.


## D8 · NWS configuration, release, and delivery

`WeatherAPIConfig` adds independently configurable `nws_alerts_url`
(`WEATHER_NWS_ALERTS_URL`, default `https://api.weather.gov/alerts/active`), `nws_points_url`
(`WEATHER_NWS_POINTS_URL`, default `https://api.weather.gov/points`), and `nws_user_agent`
(`WEATHER_NWS_USER_AGENT`, default `mcp-weather/{package_version} (https://github.com/geosp/mcp-weather)`
derived from package version at runtime/config construction). Both `/points` and `/alerts/active`
requests use `User-Agent`, `Accept: application/geo+json`, per-request total/connect timeouts 10s/5s,
and one overall 15s deadline; response bodies are capped at 2 MiB and oversized responses become
`unavailable`. Alert provider/tool stays separate from forecast tools. Update version to `0.5.0`, relock with
`uvx --from uv==0.13.5 uv lock` (add command to docs/AGENTS if missing), update docs examples
(README, QUICKSTART, configuration reference, client/tool docs, compose/Kubernetes README
versions), update `WeatherMCPServer.service_description` and server instructions for dynamic
bootstrap, record NWS egress/uncached two-request load in rollout/docs, and leave owner
merge/tag/publication. Delivery is a PR linked `Closes #7` via `github-pr`; rollback is a PR revert
plus restoring any operator-set deployment refs.

## D9 · Verification and output-size comparison plan

Deterministic offline tests use frozen injected clocks, fixture payloads for Open-Meteo and NWS
including polygon/non-polygon, multi-alert, future-onset, and oversized (>2 MiB) alerts, fake
aiohttp sessions for provider failure paths (including malformed 200 `ContentTypeError` in
forecast/geocoding), `caplog`/record-extra checks, no-cache call counts, and extended outbound
guard bindings for `mcp_weather.weather_alerts_service` and
`mcp_weather.features.weather_alerts.tool`. The manual check in
`docs/demos/2026-12-22-forecast-alerts-units/README.md` states Result, Machine, Versions, Who ran
it, Commands, and Observations, covering rolling hourly, daily, metric/imperial/auto, added
variables, timezone/offset/provenance/request ID, and NWS supported/unsupported/empty lookups
where available; live provider data is not deterministic test input. For reproducible output-size
comparison, run v0.4.0 from its tag/commit in a temporary worktree/venv and the new version against
the same local frozen Open-Meteo fixture server (same location/time/fixture, recorded server
command and fixture path); serialize `structuredContent` with
`json.dumps(structuredContent, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`.
Record bytes and ratio for hourly `hours=12` (budget <=4x v0.4.0; larger needs trimming or
justification), plus a fixture-backed mapped multi-alert payload and oversize behavior; confirm no
raw arrays, duplicated values, or compact format. Final review runs the profile contract lens,
records issue-requested extra failure/scope lenses in `reviews.md`, saves fresh reports, and uses
`github-pr` for the PR linked `Closes #7`; merge/tag/publication stay owner-only.
