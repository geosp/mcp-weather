# Notes · Forecast timing, daily forecasts, alerts, units, and metadata

## D1 · Open-Meteo rolling horizon, timezone, and date evidence

Live probes on 2026-12-22 against `https://api.open-meteo.com/v1/forecast`:

- `forecast_hours=13` with `timezone=America/New_York` and `timeformat=unixtime` at about 10:30
  local returned 13 entries starting at the 10:00 local boundary, through 22:00 local. The first
  two hourly epochs were `1797951600` (10:00 EST) and `1797955200` (11:00 EST); current `time` was
  `1797953400` (10:30 EST). Requesting the `hours+2` buffer supplies the current boundary plus margin for filtering.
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
`hours=12`; `requested_hours` is the requested integer count (list length may be lower). Request `forecast_hours=hours+2` (bounded buffer, max 50), `timeformat=unixtime`, and
`timezone=<location IANA>` or `auto` when cached timezone missing/"auto"; validate Open-Meteo response
IANA timezone before computing boundary. Boundary: `local = now_utc.astimezone(tz)`; `offset =
local.utcoffset()`; `floor_local = floor((now_utc.timestamp() + offset.total_seconds()) / 3600) * 3600`;
`candidate = datetime.fromtimestamp(floor_local - offset.total_seconds(), UTC)`; if `candidate <
now_utc`, add 3600s; advance minute-by-minute while `candidate.astimezone(tz)` has nonzero minute/
second/microsecond. Filter provider epochs `>= candidate`, take first `hours` epochs, serialize with
`zoneinfo`; no fabricated local-hour timestamp when fixed-offset provider epochs do not align with a
fractional-offset DST boundary (document provider limitation). Whole-hour US DST spring/fall exact
counts tested; fractional-offset normal conversion tested; no fractional-DST exact-hour promise.
Core: object response, object `current`, object `hourly` with numeric `time` list; missing/wrong-type
core -> `internal_error`; shorter value arrays -> null; valid short/empty `hourly.time` -> fewer/zero
entries. Daily core (`daily` object, `daily.time` numeric list) same split. Daily `date` uses provider
request-time `utc_offset_seconds` as provider-intended label (not `zoneinfo` re-derivation); sunrise/
sunset use IANA; DST daily-window limitation documented/tested. The old `{}` empty-forecast test now
expects malformed-provider failure.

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
- Precedence: invalid location/geocoding failure returns existing `ToolError` before any NWS call;
  alerts use geocoding with cache bypass (`use_cache=False` or fresh lookup) so geocoding cache is
  neither read nor written and repeated alert calls hit providers fresh.
  For successful geocoding, `/points` 200 valid Feature -> coverage supported; `/points` 400/404
  only with valid NWS Problem Details (`InvalidPoint`/unsupported point) -> `unsupported`; any
  other 400/404 (gateway/proxy/wrong URL/malformed body) or transport/timeout/5xx/malformed ->
  `unavailable`. After supported coverage, `/alerts/active` 200 valid FeatureCollection (JSON object with `features`
  list, each feature object with object `properties`; empty list allowed) -> `success` with list;
  empty/non-object/missing-or-non-list features/non-object feature or properties -> `unavailable`;
   transport/timeout/non-200/malformed/oversized (>2 MiB) -> `unavailable`.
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
`precipitation_unit=inch`. Require provider unit metadata for converted fields and validate requested non-converted metadata (`%`, `°`, UV) when present; validate raw provider unit metadata (`°C`/`°F`, `km/h`/`mp/h`,
`mm`/`inch`, `cm`/`inch`, `m`/`ft`) against the requested profile before mapping canonical display
units (`°C`/`°F`, `km/h`/`mph`, `mm`/`in`, `cm`/`in`, `m`/`ft`); provider floats are preserved
without extra rounding, and a mismatch is malformed provider data (`internal_error`), never
relabeled. `auto` is explicit: US (`country_code == "US"`, or normalized legacy country name
"United States"/"United States of America"/"USA") -> imperial, else metric (including unknown
country). `LocationData` gains optional `country_code` normalized to uppercase ISO 3166-1 alpha-2 or `None` (trim/lowercase accepted; invalid -> None), validated through `LocationInfo`; legacy entries without it remain
valid and US country name fallback yields imperial. Forecast/daily request `timezone=auto` when
cached timezone is missing/"auto" and resolve the response timezone before boundary/serialization;
alerts use `/points` `timeZone` (nullable when unsupported/unresolved); missing/unparseable forecast
response timezone -> `internal_error`.

## D4 · Additive response/model field inventory

- Shared additions: `UnitChoice`, `UnitSystem`, `WindDirection(degrees: float | None, cardinal: str | None)`;
  existing `Measurement`/`WindData` keep fields, optional `WindData.gust_speed`; `LocationData`
  adds optional `country_code` normalized to uppercase ISO alpha-2 or None and validated through `LocationInfo` (timezone valid IANA or "auto").
- `WeatherResponse` keeps `location`, `country`, `coordinates`, `timezone`, `current_conditions`,
  `hourly_forecast`, `data_source`; adds `unit_system`, `requested_hours: int`, `retrieved_at` UTC,
  `current_age_seconds: int | None`, `current_source`, `forecast_source`, `request_id`.
- `CurrentConditions` keeps `temperature`, `feels_like`, `humidity`, `precipitation`, `wind`,
  `weather`, `time`; adds `weather_code: int | None`, `is_day: bool | None`, `cloud_cover`,
  `uv_index`, `rain`, `showers`, `snowfall`; `weather`/`time` nullable.
- `HourlyForecast` keeps `time`, `temperature`, `precipitation_probability`, `precipitation`,
  `weather`, `wind_speed`; adds `weather_code`, `feels_like`, `humidity`, `wind_direction`,
  `wind_gusts`, `cloud_cover`, `uv_index`, `rain`, `showers`, `snowfall`, `snow_depth`, `is_day`;
  `weather` nullable.
- `DailyWeatherResponse` has `location`, `country`, `coordinates`, `timezone`, `requested_days`,
  `unit_system`, `retrieved_at`, `forecast_source`, `data_source`, `request_id`, `daily_forecast`;
  each `DailyForecast` has `date`, `weather`, `weather_code`, `temperature_max`, `temperature_min`,
  `feels_like_max`, `feels_like_min`, `precipitation_probability_max`, `precipitation_total`,
  `wind_speed_max`, `wind_gusts_max`, `wind_direction`, `sunrise`, `sunset`, `uv_index_max`.
- `WeatherAlertsResponse` has `location`, `country`, `coordinates`, `timezone: str | None`, `provider:
  "NWS"`, `coverage` (`provider`, `scope`, `supported: bool | None`, `office`, `forecast_zone`,
  `county`), `retrieved_at`, `status`, `alerts`, `request_id`; `WeatherAlert` maps NWS keys per R6
  (`instruction`, `area_desc`, `message_type`, `sender_name`, `source_url`/`source_id`), preserves
  unknown/null fields. `GeocodingResponse` adds only `request_id`; kit error envelopes unchanged.
- `current_age_seconds` = `None` if current time missing/unparseable/future else
  `int((retrieved_at - current_time).total_seconds())` (nonnegative floor); wrong-type time malformed.
- All four successful/typed alert results carry `request_id`; correlated logs inside middleware scope
  carry it; kit error envelopes/logs omit it. `is_day` bool|null from provider 0/1. Legacy
  `ForecastRequest` remains deprecated 1-7; `DailyWeatherRequest` 1-16.

`HourlyWeatherRequest(LocationRequest)` owns hourly `hours`/`units`; legacy `ForecastRequest` unchanged (1-7).

## D5 · Correlation mechanics

Kit has no correlation helper/formatter; FastMCP exposes client-controlled request_id. Add a
ContextVar plus middleware returned by `WeatherMCPServer.create_middleware()`: outer `call_tool`/
proxy generates `uuid4().hex`, enters scope for the whole call, and resets after; dynamic inner
tool reuses it; direct service calls create fallback scope. Add `request_id` to all four successful
and all typed alert results; kit error envelopes/logs unchanged and omit it. Update existing
hourly/geocoding tool-handler logs and weather/geocoding/alert provider logs to correlated helpers;
remove raw upstream-body logging and never interpolate `{e}`/arbitrary exception text—log fixed safe
message plus exception class. Tests inspect `caplog.records` and all record extra attributes for
raw-body/secret/sentinel-exception absence and returned request IDs; two calls differ; dynamic logs
reuse outer ID. Correlated logs are those emitted inside our middleware/service scope; kit outer
error normalization log cannot see the reset context and stays unchanged.

## D6 · Enriched variables and null handling

Request documented Open-Meteo keys only. Map current/hourly fields to shared models: `wind_speed_10m`
-> existing `wind_speed` and `WindData.gust_speed` for current, `wind_gusts_10m` ->
`wind_gusts`/gust speed, `wind_direction_10m` -> degrees/cardinal via existing formatter,
`apparent_temperature` -> `feels_like`, `relative_humidity_2m` -> `humidity`, `cloud_cover`,
`uv_index` (current and hourly), `weather_code`, `rain`, `showers`, `snowfall`, `snow_depth`
(hourly only; current request omits it), and `is_day` (provider 0/1 -> bool, null when absent). Add one parameterized
`_fetch_weather` helper in `mcp_weather/weather_service.py` used by hourly and daily so
network-error mapping for bounded body read, malformed 200 JSON decode outside the network exception block -> `internal_error`, unit metadata validation, and sanitized
correlation logs do not drift; apply the same decode fix in `mcp_weather/geocoding_service.py`. Do not
infer rain/snow/ice from total precipitation/temperature; use provider components. Snow depth is a
distinct depth measurement in provider metadata units (`m`/`ft`), not liquid-equivalent
precipitation. Unknown/missing WMO codes never become clear skies; missing weather/direction/time
values stay null as in D4 (wrong-type time malformed), and unit metadata mismatch is
malformed-provider (`internal_error`), never relabeled.

## D7 · Error taxonomy

- Signature validation: missing/non-string invalid location, non-integer/out-of-range hours/days,
  invalid units -> `invalid_arguments`.
- Location request validation empty/whitespace/over-100-char -> `ToolError("Invalid location")`
  before any provider/NWS call.
- Geocoding failures keep `tool_error` (`Location not found` / `Geocoding service unavailable`);
  forecast/geocoding provider failures keep fixed `Weather service unavailable` with `from None`;
  malformed forecast/geocoding 200 JSON decode and malformed core data -> `internal_error` in both services; network/timeout/body-read `ClientError` keep provider failure mapping; unit-metadata mismatch -> `internal_error`.
- Alert statuses: only valid `InvalidPoint` Problem Details (HTTP 400/404, `Content-Type:
  application/problem+json`, exact `type`, matching `status`) -> `unsupported`; other 400/404,
  gateway/proxy/malformed, transport/timeout/5xx/oversize (>2 MiB) -> typed `unavailable`;
  validation/geocoding failures stay `tool_error`; unexpected bugs -> `internal_error`.
- All typed alert results (`success`/`unavailable`/`unsupported`) carry `request_id`; kit error
  envelopes omit it. ADR-0002 departure recorded in `docs/decision-log.md` during phase 3 as a new
  row qualifying/superseding both earlier provider rows; close ADR review records superseding ADR
  decision while ADR-0002 remains for other providers.

## D8 · NWS configuration, release, and delivery

`WeatherAPIConfig` adds independent `nws_alerts_url` (`WEATHER_NWS_ALERTS_URL`, default
`https://api.weather.gov/alerts/active`), `nws_points_url` (`WEATHER_NWS_POINTS_URL`, default
`https://api.weather.gov/points`), and `nws_user_agent` (`WEATHER_NWS_USER_AGENT`, default derived
via existing `importlib.metadata.version`/`PackageNotFoundError` fallback as
`mcp-weather/{version} (https://github.com/geosp/mcp-weather)`). Both endpoints send `User-Agent`/
`Accept: application/geo+json`, per-request total/connect timeouts 10s/5s, one overall 15s deadline,
and 2 MiB cap; up to three uncached upstream requests per alert call (zero on validation/geocoding failure, one
on `/points` failure/invalid-point). Update version to `0.5.0`, relock with `uvx --from uv==0.13.5
uv lock` (add to root `AGENTS.md` checks if missing), update docs/examples/compose/Kubernetes
versions, update `WeatherMCPServer.service_description`/server instructions for dynamic bootstrap,
document NWS egress/load, and leave owner merge/tag/publication. Delivery is a PR linked
`Closes #7` via `github-pr`; rollback is a PR revert plus restoring deployment refs.

## D9 · Verification and output-size comparison plan

Deterministic offline tests use frozen injected clocks (ensure `tzdata` runtime dependency/CI check if system tzdata absent), fixture payloads for Open-Meteo and NWS
including polygon/non-polygon, multi-alert, future-onset, oversized (>2 MiB), fake aiohttp
sessions for provider failure paths including malformed 200 JSON/body-read errors in forecast/geocoding,
`caplog.records`/extra sentinel-body and sentinel-exception checks, no-cache call counts, exact
field-set updates (`tests/test_contract.py:110-118,230`, `tests/test_weather_service.py`,
`tests/test_provider_errors.py` (all provider-error fixtures)), and outbound guard additions for
`mcp_weather.weather_alerts_service` and `mcp_weather.features.weather_alerts.tool`.
The manual check in `docs/demos/2026-12-22-forecast-alerts-units/README.md` records Result, Machine,
Versions, Who ran it, Commands, and Observations for rolling hourly/daily, units/auto, variables,
timezone/offset/provenance/request ID, and NWS supported/unsupported/empty lookups; live provider
data is not deterministic test input. Output-size comparison uses one local frozen Open-Meteo
fixture dataset served by a local fixture server (including `/v1/search` geocoding fixture or
pre-seeded cache) that transforms response shape by request parameters (v0.4.0 tag
`v0.4.0` `forecast_days=1` ISO strings vs new `forecast_hours`/`timeformat=unixtime`),
pins the new service injected clock to the fixture timestamp, records commands, and asserts both
outputs contain 12 hourly entries and geocoding never hits the network; serialize `structuredContent` with
`json.dumps(structuredContent, separators=(",", ":"), ensure_ascii=False).encode("utf-8")` for
hourly `hours=12` (acceptance: bytes <=4x v0.4.0; >4x fails unless owner-approved trimming/
justification recorded) plus fixture-backed mapped multi-alert payload and oversize behavior; no
raw arrays, duplicated values, or compact format. Final review runs profile contract lens, records
owner-requested failure/scope lenses in `reviews.md`, saves fresh reports, and uses `github-pr` for
the PR linked `Closes #7`; merge/tag/publication stay owner-only.

## Close-time ADR review (2026-12-23 pre-close / 2026-12-24 close)

ADR-0002 remains accepted for forecast/geocoding error handling. NWS alert typed
`unavailable`/`unsupported` results with null alerts are the narrow recorded departure from its
provider-failure rule, qualified in `docs/decision-log.md` and recorded in plan frontmatter
`adr_review: 2026-12-23`; no superseding ADR is opened.
