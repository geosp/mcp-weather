# Manual verification · v0.5.0 forecast timing, daily forecasts, alerts, units, and metadata

- **Result:** pass
- **Machine:** AMD Ryzen 9 8945HS with Radeon 780M Graphics, 16 logical CPUs; Linux x86_64 (Fedora kernel 7.3.9-300.fc45); no discrete GPU used.
- **Versions:** commit `f4ccd41` (verification record added in the follow-up docs commit); Python 3.13.9; uv 0.9.4 (runtime) and uv 0.13.5 (lock check); mcp-weather 0.5.0; mcp-service-kit 0.4.1; FastMCP 4.1.3; tzdata 2026.6. Comparison baseline: tag `v0.4.0` (commit `6689c77`) in a temporary worktree/venv.
- **Who ran it:** Kilo agent, delegated by the owner.

## Commands

Run from the repository checkout (set `REPO`/`TMP` if your paths differ):

```bash
REPO="${REPO:-$(git rev-parse --show-toplevel)}"
TMP="${TMP:-/tmp/kilo}"
```

Documented AGENTS checks from a clean checkout at commit `f4ccd41`:

```bash
rm -rf "$TMP/mcp-weather-clean"
git -C "$REPO" worktree prune
git -C "$REPO" worktree add --detach "$TMP/mcp-weather-clean" f4ccd41
(cd "$TMP/mcp-weather-clean" && uv sync --locked)
(cd "$TMP/mcp-weather-clean" && uv run ruff check .)
(cd "$TMP/mcp-weather-clean" && uv run ruff format --check .)
(cd "$TMP/mcp-weather-clean" && uv run mypy)
(cd "$TMP/mcp-weather-clean" && uv run pytest -q)
(cd "$TMP/mcp-weather-clean" && uv run .agents/sync_agents.py --check)
(cd "$TMP/mcp-weather-clean" && uvx --from uv==0.13.5 uv lock --check)
```

Fixture-backed output-size, geocoding, and alert checks (local frozen fixture server on loopback
serving `/v1/search`, `/v1/forecast`, and NWS point/alert routes; v0.4.0 baseline from tag):

```bash
rm -rf "$TMP/mcp-weather-v040"
git -C "$REPO" worktree prune
git -C "$REPO" worktree add --detach "$TMP/mcp-weather-v040" v0.4.0
(cd "$TMP/mcp-weather-v040" && uv sync --locked)
uv run python "$REPO/docs/demos/2026-12-22-forecast-alerts-units/fixture_check.py" \
  --legacy-python "$TMP/mcp-weather-v040/.venv/bin/python"
```

Live HTTP smoke (Open-Meteo + NWS):

```bash
uv run mcp-weather --mode http --host 127.0.0.1 --port 3997 --no-auth
uv run python docs/demos/2026-12-22-forecast-alerts-units/live_smoke.py \
  --url http://127.0.0.1:3997/mcp
uv run python tools/test_weather_mcp_client.py \
  --url http://127.0.0.1:3997/mcp "Tallahassee, FL, USA"
```

Live unavailable observation using unreachable NWS URLs on a separate loopback server:

```bash
WEATHER_NWS_POINTS_URL=http://127.0.0.1:9/points \
WEATHER_NWS_ALERTS_URL=http://127.0.0.1:9/alerts/active \
  uv run mcp-weather --mode http --host 127.0.0.1 --port 3996 --no-auth
uv run python tools/test_weather_mcp_client.py \
  --url http://127.0.0.1:3996/mcp "Tallahassee, FL, USA"
```

## Observations

### Clean checkout checks

- `uv sync --locked` installed mcp-weather 0.5.0 from the clean worktree.
- `ruff check .`, `ruff format --check .` (49 files), `mypy` (27 source files), and
  `.agents/sync_agents.py --check` all passed.
- `pytest -q` passed: 367 passed, 165 warnings (key-value store stability warnings only).
- `uvx --from uv==0.13.5 uv lock --check` resolved 108 packages with no changes.
- Version/UA checks passed: metadata/`__version__` = 0.5.0; `tzdata` dependency installed and
  `ZoneInfo` available; default NWS User-Agent is
  `mcp-weather/0.5.0 (https://github.com/geosp/mcp-weather)` with the package fallback verified.

### Live smoke: tools, rolling hourly, daily, units/auto, provenance, correlation

- Eager tool catalog: `geocode_location`, `get_daily_weather`, `get_hourly_weather`,
  `get_weather_alerts`.
- Hourly metric Tallahassee: `unit_system=metric`, `requested_hours=12`, 12 rolling entries from
  `2026-12-23T11:00:00-05:00` through `2026-12-23T22:00:00-05:00`; current time
  `2026-12-23T10:30:00-05:00`, `current_age_seconds=801`; current weather `Moderate rain`
  (`weather_code=63`); timezone `America/New_York`; `retrieved_at=2026-12-23T15:43:21.875352Z`;
  `request_id` present; `current_source="Open-Meteo model estimate (not a station observation)"`,
  `forecast_source="Open-Meteo model forecast"`,
  `data_source="Open-Meteo API (https://open-meteo.com)"`.
- Variables observed (keys): current = cloud_cover, feels_like, humidity, is_day, precipitation,
  rain, showers, snowfall, temperature, time, uv_index, weather, weather_code, wind; hourly =
  cloud_cover, feels_like, humidity, is_day, precipitation, precipitation_probability, rain,
  showers, snow_depth, snowfall, temperature, time, uv_index, weather, weather_code,
  wind_direction, wind_gusts, wind_speed.
- Units/auto: US `auto` -> `unit_system=imperial`, temperature `°F`, wind `mph`; France `auto` ->
  `unit_system=metric`, temperature `°C`; hourly default remained metric.
- Daily Tallahassee `days=3, units="auto"`: `unit_system=imperial`, `requested_days=3`, 3 records
  dated `2026-12-23`, `2026-12-24`, `2026-12-25`; first record max `73.1 °F`, min `63.5 °F`,
  precipitation probability max `79.0 %`, precipitation total `1.417 in`, wind speed max
  `25.6 mph`, gusts `52.6 mph`, sunrise `2026-12-23T07:30:55-05:00`, sunset
  `2026-12-23T17:41:51-05:00`; `forecast_source`/`data_source` present; no `current_source`;
  `retrieved_at` ended in `Z`; `request_id` present.
- `geocode_location` returned Tallahassee, United States, `America/New_York`,
  `30.43826,-84.28073`, and a `request_id`.
- Updated `tools/test_weather_mcp_client.py` completed all four tool sections successfully
  against the live server.
- Post-correction live smoke at `f4ccd41` (alert collection-type, chronology, and weather-code
  corrections): 12 metric hourly entries rolling from `2026-12-24T01:00:00-05:00`, US `auto`
  imperial `°F`, daily `auto` 3 imperial records dated `2026-12-24`..`2026-12-26`, and NWS
  statuses success, success empty, and unsupported; deterministic fixture check remained
  9177/3367 bytes (2.726x) with typed multi/empty/unsupported/unavailable/oversize results.

### NWS alert lookups observed statuses

| Attempt | Source | Observed status | Details |
| --- | --- | --- | --- |
| Tallahassee, FL, USA | live | `success` | 2 alerts (Tornado Watch Extreme/Future; Flood Watch Severe/Future), coverage supported true, office `TAE`, timezone `America/New_York` |
| Honolulu, HI, USA | live | `success` | 1 alert (Coastal Flood Statement Minor/Expected), office `HFO`, timezone `Pacific/Honolulu` |
| Boise, ID, USA | live | `success` (empty) | `alerts=[]`, coverage supported true, office `BOI`, timezone `America/Boise` |
| Paris, France | live | `unsupported` | `alerts=null`, coverage supported false, timezone `Europe/Paris` |
| Tallahassee, FL, USA (unreachable NWS override) | live HTTP server override | `unavailable` | Client printed `Status: unavailable`, `Coverage supported: None`, `Alerts could not be checked; do not treat this as no active alerts.`; JSON observation had `alerts=null`, coverage supported null, timezone `America/New_York` |
| Fixture `nws` multi-alert | local fixture | `success` | 2 alerts ordered Extreme/Immediate then Severe/Future; future onset and distinct `ends`/`expires` preserved; `source_url`/`source_id` preserved; office `TAE` |
| Fixture `nws-empty` | local fixture | `success` (empty) | `alerts=[]`, coverage supported true |
| Fixture `nws-unsupported` | local fixture | `unsupported` | Valid 404 `application/problem+json` InvalidPoint; `alerts=null`, coverage supported false |
| Fixture `nws-unavailable` | local fixture | `unavailable` | Points 503; `alerts=null`, coverage supported null |
| Fixture `nws-oversize` | local fixture | `unavailable` | >2 MiB alerts body; `alerts=null`, coverage supported true, office `TAE`, never truncated |

### Fixture-backed output-size and geocoding comparison

- One local frozen fixture server served one base dataset transformed by request parameters:
  `/v1/search` geocoding plus `/v1/forecast` returning new-format unixtime data for
  `timeformat=unixtime&forecast_hours=14` and legacy ISO data for `forecast_days=1`. Both versions
  resolved location owner name `Fixture Tallahassee`; the script asserted exactly 2 fixture
  requests per version (`/v1/search` then `/v1/forecast`) with the expected query params, and
  blocked non-loopback `getaddrinfo` calls so geocoding never hit external network.
- Same location (`Tallahassee, FL, USA`), same dataset values, and pinned new-version clock
  `2026-12-22T15:00:00Z`; both v0.5.0 (version asserted) and v0.4.0 from tag `v0.4.0` (version
  asserted in the baseline child) returned 12 hourly entries with matching overlapping local
  hours and temperatures.
- Serialization was exactly
  `json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`.
- v0.5.0 hourly `structuredContent` bytes: **9177**; v0.4.0 bytes: **3367**; ratio **2.726x**
  (acceptance `<= 4x`: pass).
- v0.5.0 entries spanned `2026-12-22T10:00:00-05:00` to `2026-12-22T21:00:00-05:00`; v0.4.0
  entries spanned the same local hours without offsets.
- No compact output format was introduced; the server and models keep the documented payload
  fields.
- Fixture-backend alert checks mapped the multi-alert payload (`fixture-alert-2` then
  `fixture-alert-1`), observed typed empty/unsupported/unavailable results, and confirmed the
  valid-JSON oversize response (>2 MiB) returned typed `unavailable` with null alerts and no
  truncation (the cap, not JSON decode, caused the unavailable result).
