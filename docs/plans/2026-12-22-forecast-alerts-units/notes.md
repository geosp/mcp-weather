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
  `snowfall`, `snow_depth`) and hourly (`temperature_2m`, `apparent_temperature`,
  `relative_humidity_2m`, `precipitation_probability`, `precipitation`, `rain`, `showers`,
  `snowfall`, `snow_depth`, `weather_code`, `wind_speed_10m`, `wind_gusts_10m`,
  `wind_direction_10m`, `cloud_cover`, `uv_index`, `is_day`). Current `uv_index`, `snow_depth`,
  and all listed hourly fields returned values in probes.
- Daily selected variables: `weather_code`, `temperature_2m_max`, `temperature_2m_min`,
  `apparent_temperature_max`, `apparent_temperature_min`, `precipitation_sum`,
  `precipitation_probability_max`, `wind_speed_10m_max`,
  `wind_gusts_10m_max`, `wind_direction_10m_dominant`, `sunrise`, `sunset`, `uv_index_max`.
- Hourly/current semantics: Open-Meteo temperature is instantaneous at the timestamp; precipitation,
  gusts, UV averages, and precipitation probability may describe the interval ending at the
  timestamp. The first selected timestamp may summarize part of an already elapsed interval; do not
  relabel past-period aggregates as future-period measurements. Document this in instructions.

Implementation mechanics: an injected UTC clock (`Callable[[], datetime]`) supplies `now`; select
the first local hourly boundary at or after `now` (next boundary unless exactly on the hour),
request `forecast_hours=hours+1`, filter provider epochs `>= boundary` and keep requested count.
Required core provider structures are an object response, an object `current`, and an object
`hourly` whose `time` is a list of numeric epochs; missing/non-list/wrong-type core structures fail
as malformed provider payloads (`internal_error`). Shorter numeric value arrays produce null at
missing indexes; extra values are ignored; no timestamps are fabricated. The old test expecting an
empty forecast for `{}` becomes a malformed-provider failure test.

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
- Availability contract: `/points` 200 valid Feature -> coverage supported; `/points` 400/404
  invalid point -> `unsupported`; `/points` transport/timeout/5xx/malformed -> `unavailable`.
  After supported coverage, `/alerts/active` 200 valid FeatureCollection -> `success` with list
  (empty allowed); transport/timeout/non-200/malformed -> `unavailable`. All non-success states
  return `alerts: null`. NWS does not carry every official product (for example SPC SEL text); the
  coverage scope is stated in the response/instructions. `coverage` is always present with
  `provider`, `scope`, `supported: bool | null` (true success, false unsupported, null when
  `/points` coverage could not be verified), and optional office/zone/county metadata.
- No alert result caching; each call verifies and retrieves fresh data. Geocoding cache TTL is
  independent. Separate service/session means alert failure never invalidates forecast retrieval.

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
`precipitation_unit=inch`. Validate response unit metadata against the expected profile before
mapping; a mismatch is a malformed-provider failure rather than relabeling. `auto` is explicit:
US (`country_code` US, or normalized country name fallback) -> imperial, else metric (including
unknown country). `LocationData` gains optional `country_code`; legacy entries without it remain
valid.

## D4 · Additive response/model field inventory

- Shared additions: `UnitChoice = Literal["metric", "imperial", "auto"]`,
  `UnitSystem = Literal["metric", "imperial"]`, `WindDirection(degrees, cardinal)`; existing
  `Measurement`/`WindData` keep fields, with `WindData.gust_speed` optional. `LocationData` adds
  optional `country_code`.
- `WeatherResponse` keeps `location`, `country`, `coordinates`, `timezone`, `current_conditions`,
  `hourly_forecast`, `data_source`; adds `unit_system`, `requested_hours` (or equivalent horizon
  metadata), `retrieved_at`, `current_age_seconds`, `current_source`, `forecast_source`,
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
- `WeatherAlertsResponse` has `location`, `country`, `coordinates`, `timezone`, `provider`,
  `coverage` (`provider`, `scope`, `supported: bool | None`, optional `office`/`forecast_zone`/
  `county`), `retrieved_at`, `status`, `alerts`, `request_id`; `WeatherAlert` fields map NWS keys:
  `id`<-`properties.id`/`feature.id`, `event`<-`event`, `severity`<-`severity`, `urgency`<-`urgency`,
  `certainty`<-`certainty`, `headline`<-`headline`, `description`<-`description`,
  `instruction`<-`instruction`, `area_desc`<-`areaDesc`, `status`<-`status`,
  `message_type`<-`messageType`, `sent`<-`sent`, `effective`<-`effective`, `onset`<-`onset`,
  `ends`<-`ends`, `expires`<-`expires`, `sender_name`<-`senderName`, `source`<-`web` or `@id`.
  `WeatherAlert` preserves listed fields with `None` when absent. Existing `GeocodingResponse` adds
  `request_id`.
- Missing weather code -> nullable `weather_code: null` and `weather: null`; unknown non-null code
  keeps `weather_code` and yields `Unknown (<code>)`; missing wind direction -> `degrees: null` and
  `cardinal: null` (never `N`). All measurements keep a unit even when value null. This nullable
  schema change is documented in Assumptions; existing field names remain.

## D5 · Correlation mechanics

The kit exposes no correlation-ID helper or formatter; FastMCP exposes a client-controlled
`request_id` on its context. Minimal implementation: a ContextVar plus a small middleware returned
by `WeatherMCPServer.create_middleware()`. On a top-level tool call generate `uuid4().hex`, enter
the context, log the tool/request ID, and restore afterward; in dynamic mode the outer proxy call
creates it and inner tool calls reuse it. Services called directly create a fallback ID in a scope
so responses and logs share it. Add `request_id` to all four typed responses. Log helpers include
`request_id` in the log record/message; remove existing raw upstream-body logging from
weather/geocoding/alert providers and never log secrets. Tests use `caplog` with sentinel upstream
bodies to assert the sentinel is absent and log records carry the returned `request_id`; dynamic
inner tool logs reuse the outer proxy ID, and two calls produce different IDs. Keep the existing
kit error envelopes/messages unchanged.

## D6 · Enriched variables and null handling

Request documented Open-Meteo keys only. Map `wind_speed_10m` -> existing `wind_speed` and
`wind`/`WindData.gust_speed` for current, `wind_gusts_10m` -> `wind_gusts`/gust speed,
`wind_direction_10m` -> degrees/cardinal via existing formatter, `apparent_temperature` ->
`feels_like`, `relative_humidity_2m` -> `humidity`, `cloud_cover`, `uv_index`, `weather_code`,
`rain`, `showers`, `snowfall`, `snow_depth` (hourly), and `is_day` (provider 0/1 -> bool).
Do not infer rain/snow/ice from total precipitation and temperature; use provider components.
Snow depth is a distinct depth measurement in provider metadata units (`m`/`ft`), not
liquid-equivalent precipitation. Unknown/missing WMO codes never become clear skies; missing
weather/direction values stay null as in D4, and unit metadata mismatch is a malformed-provider
failure (`internal_error`), never relabeled.

## D7 · Error taxonomy

- FastMCP signature validation: missing/non-string invalid location arguments, non-integer/out-of-
  range `hours`/`days`, and invalid `units` -> `invalid_arguments`.
- Handler request validation for empty/whitespace/over-100-character `location` -> fixed
  `ToolError("Invalid location")`.
- Geocoding failures -> existing `"Location not found"` /
  `"Geocoding service unavailable"` `tool_error`; forecast provider failures -> existing fixed
  `"Weather service unavailable"` `tool_error` with `from None`; malformed forecast/daily provider
  payloads or unit-metadata mismatch -> `internal_error`.
- Alert provider timeout/HTTP/network/malformed/coverage failure -> typed `WeatherAlertsResponse`
  with `status: unavailable`, `alerts: null`; unsupported geography -> `status: unsupported`,
  `alerts: null`; geocoding failures keep `tool_error`. Unexpected bugs still normalize to
  `internal_error`.
- Alert sorting preserves all features: severity rank Extreme=0, Severe=1, Moderate=2, Minor=3,
  Unknown=4, other after known (casefold); then urgency Immediate=0, Expected=1, Future=2, Past=3,
  Unknown=4, other after known; then `id` string (missing/None sorts after non-null) and provider
  index as final stable tie-break. Missing classification sorts at Unknown rank but remains null in
  output. Do not filter by future onset. This deliberately extends ADR-0002 for alert provider
  failures; record the departure in `docs/decision-log.md` during implementation.


## D8 · NWS configuration, release, and delivery

`WeatherAPIConfig` adds `nws_alerts_url` (`https://api.weather.gov/alerts/active`),
`nws_points_url` (`https://api.weather.gov/points`), and `nws_user_agent`
(`WEATHER_NWS_USER_AGENT`; default `mcp-weather/0.5.0 (https://github.com/geosp/mcp-weather)`).
Alert requests use `Accept: application/geo+json`, bounded timeout (`total=15, connect=5` or
equivalent), and a fresh `ClientSession`. The alert provider/tool stays separate from forecast
tools. Update version to `0.5.0`, relock with the project's uv lock command, update docs examples
(README, QUICKSTART, configuration reference, client/tool docs, compose/Kubernetes README version
references), and leave owner merge/tag/publication. Delivery is a PR linked `Closes #7`; rollback
is a PR revert plus restoring any operator-set deployment refs.

## D9 · Verification and output-size comparison plan

Deterministic offline tests use frozen injected clocks, fixture payloads for Open-Meteo and NWS
including polygon/non-polygon and future-onset alerts, fake aiohttp sessions for provider failure
paths, and the extended outbound guard. The manual check in
`docs/demos/2026-12-22-forecast-alerts-units/README.md` must state Result, Machine, Versions, Who
ran it, Commands, and Observations, covering rolling hourly, daily, metric/imperial/auto, added
variables, timezone/offset/provenance/request ID, and NWS supported/unsupported/empty lookups,
without making live weather/alert presence a deterministic test dependency. Its output-size
comparison records serialized `structuredContent` bytes for v0.4.0 `get_hourly_weather` hours=12
versus new hours=12 (budget: no more than 4× v0.4.0; larger requires payload trimming or
justification in notes) and one representative mapped alert payload; confirm no raw arrays,
duplicated values, or compact format were added.
