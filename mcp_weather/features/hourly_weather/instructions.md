Get upcoming hourly weather for a location using Open-Meteo API

This tool returns current conditions plus a rolling hourly forecast starting at the next
local hourly boundary (or the current boundary when the request is exactly on the hour).
It is suitable for questions like:
- "What's the weather in Paris?"
- "Will it rain in Tokyo in the next few hours?"
- "What's the temperature in New York right now?"
- "Is it windy or humid in Vancouver this afternoon?"

Features:
    - Current temperature, feels-like temperature, humidity, wind, gusts, precipitation,
      cloud cover, UV index, rain/showers/snowfall, and day/night state when provided
    - Rolling hourly forecast (1-48 upcoming hours; default 12)
    - Metric, imperial, or explicit auto units (auto: US -> imperial, otherwise metric)
    - Offset-aware timestamps in the location's IANA timezone
    - Provenance fields identifying Open-Meteo model estimates and forecasts
    - Per-call request correlation ID
    - No API key required (uses free Open-Meteo API)

Data Source:
    Open-Meteo API (https://open-meteo.com)
    Current conditions are model-derived estimates from Open-Meteo, not station observations.
    Hourly values are model forecasts for the provider timestamps. Open-Meteo hourly
    precipitation, precipitation probability, wind gusts, and UV values may describe the
    interval ending at the timestamp; the first selected timestamp may summarize part of an
    already elapsed interval. Do not relabel past-period aggregates as future-period measurements.

Args:
    location (str): City name or "City, Country"/"City, State, USA" location string
        Examples: "Tallahassee", "New York", "London, UK", "Tokyo, Japan"
    hours (int): Number of upcoming local hours to return, 1-48 (default 12)
    units (str): "metric" (default), "imperial", or "auto" (explicit opt-in)

Returns:
    WeatherResponse: Structured weather data containing:
        - location, country, coordinates, timezone
        - unit_system: effective "metric" or "imperial"
        - requested_hours: requested hourly horizon count (list may be shorter if upstream is short)
        - retrieved_at: UTC retrieval timestamp (RFC 3339 Z)
        - current_age_seconds: age of current model timestamp in whole seconds, or null if unknown/future
        - current_source / forecast_source: fixed provenance labels
        - request_id: per-call correlation identifier
        - current_conditions: model current snapshot with temperature, feels_like, humidity,
          precipitation, wind (speed/gusts/direction), weather_code, weather, time, is_day,
          cloud_cover, uv_index, rain, showers, snowfall; missing values are null and unknown
          WMO codes render as "Unknown (<code>)"
        - hourly_forecast: upcoming records with time (offset-aware ISO), temperature, feels_like,
          humidity, precipitation_probability, precipitation, rain, showers, snowfall, snow_depth,
          wind_speed, wind_gusts, wind_direction, cloud_cover, uv_index, weather_code, weather,
          is_day
        - data_source: Attribution to Open-Meteo API

Raises:
    ToolError: "Invalid location" when location is empty/whitespace-only or over 100 characters;
      "Location not found", "Geocoding service unavailable", or "Weather service unavailable" for
      provider failures; unexpected/malformed provider payloads return internal_error.

Notes:
    - Forecast times are upcoming local instants; elapsed hours are filtered out.
    - Open-Meteo uses a fixed request-time offset for hourly epochs; timestamps are converted with
      IANA timezone rules and carry explicit offsets. Provider hourly epochs may not align with a
      fractional-offset DST local hour, so the first returned epoch is the first provider epoch at
      or after the computed boundary.
    - Missing measurements are null, never zero/clear-sky defaults. Rain/showers/snowfall are
      provider components, not inferred from total precipitation and temperature.
    - Geocoding results are cached; weather data is fetched fresh.
    - No alert data is included. Forecast responses must not be used to claim "no alerts".
      Consult get_weather_alerts for warnings, watches, advisories, severe-weather or safety
      questions, and weather briefings that make alert claims. get_weather_alerts reports
      status success (alerts list, possibly empty), unavailable (alerts could not be checked),
      or unsupported (no NWS support); only a verified success with an empty list supports
      saying no active alerts were reported.
