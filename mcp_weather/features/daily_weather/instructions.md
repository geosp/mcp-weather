Get a multi-day daily weather forecast for a location using the Open-Meteo API

This tool returns one chronological local daily record per forecast day, starting with
today's local date. It is suitable for questions like:
- "What's the five-day forecast for Paris?"
- "Will it rain in Tokyo this week?"
- "What are the high and low temperatures in New York for the next three days?"
- "When are sunrise and sunset in Vancouver tomorrow?"

Features:
    - Daily local date, weather description and numeric WMO weather_code
    - High/low temperature and apparent temperature, precipitation probability maximum,
      precipitation total, maximum wind speed and gusts, dominant wind direction,
      sunrise/sunset, and maximum UV index
    - Bounded horizon (1-16 days; default 7)
    - Metric, imperial, or explicit auto units (auto: US -> imperial, otherwise metric)
    - Offset-aware sunrise/sunset instants in the location's IANA timezone
    - Provenance fields identifying Open-Meteo model forecasts
    - Per-call request correlation ID
    - No API key required (uses free Open-Meteo API)

Data Source:
    Open-Meteo API (https://open-meteo.com)
    Daily values are model forecast aggregates, not station observations or official
    warnings. Open-Meteo's daily weather_code is the day's most severe forecast
    condition, not a whole-day narrative; it is not an official alert. Use the dedicated
    weather alerts tool for warnings and safety questions, and never infer "no alerts"
    from a daily forecast.

Args:
    location (str): City name or "City, Country"/"City, State, USA" location string
        Examples: "Tallahassee", "New York", "London, UK", "Tokyo, Japan"
    days (int): Number of daily records to return, 1-16 (default 7), including today
    units (str): "metric" (default), "imperial", or "auto" (explicit opt-in)

Returns:
    DailyWeatherResponse: Structured daily weather data containing:
        - location, country, coordinates, timezone
        - requested_days: requested daily horizon count (list may be shorter if upstream is short)
        - unit_system: effective "metric" or "imperial"
        - retrieved_at: UTC retrieval timestamp (RFC 3339 Z)
        - forecast_source: fixed Open-Meteo model forecast provenance label
        - data_source: Attribution to Open-Meteo API
        - request_id: per-call correlation identifier
        - daily_forecast: chronological records with date (provider-intended local ISO date),
          weather, weather_code, temperature_max, temperature_min, feels_like_max,
          feels_like_min, precipitation_probability_max, precipitation_total,
          wind_speed_max, wind_gusts_max, wind_direction, sunrise, sunset, uv_index_max;
          missing values are null and unknown WMO codes render as "Unknown (<code>)"
        - There is no current_source field; daily records are forecasts only

Raises:
    ToolError: "Invalid location" when location is empty/whitespace-only or over 100 characters;
      "Location not found", "Geocoding service unavailable", or "Weather service unavailable" for
      provider failures; unexpected/malformed provider payloads return internal_error.

Notes:
    - Today's aggregate can include earlier hours already elapsed today.
    - Longer-range forecasts are less certain than near-term forecasts.
    - precipitation_probability_max is the maximum hourly precipitation probability over the
      day, not the probability of precipitation at any time during the entire day.
    - Open-Meteo daily aggregates use the fixed UTC offset from the time of the request and
      24-hour windows rather than tracking daylight-saving transitions within the horizon.
      Daily date labels preserve the provider's intended calendar dates under that fixed
      offset; sunrise and sunset instants are converted with IANA timezone rules. For
      horizons that cross a DST transition, the underlying provider daily aggregation window
      can be shifted; this limitation is not corrected by client re-aggregation.
    - Missing measurements are null, never zero/clear-sky defaults.
    - Geocoding results are cached; weather data is fetched fresh.
    - No alert data is included. Forecast responses must not be used to claim "no alerts".
      Consult get_weather_alerts for warnings, watches, advisories, severe-weather or safety
      questions, and weather briefings that make alert claims. get_weather_alerts reports
      status success (alerts list, possibly empty), unavailable (alerts could not be checked),
      or unsupported (no NWS support); only a verified success with an empty list supports
      saying no active alerts were reported.
