Call get_weather_alerts to get authoritative US National Weather Service (NWS) active weather alerts
for a location.

Use this tool for warnings, watches, advisories, severe-weather or safety questions, and any
weather briefing that makes an alert claim. Forecast tools alone must never justify "no alerts".
It geocodes the location freshly (bypassing the geocoding cache) and queries NWS directly; results
are not cached.

Features:
    - Explicit availability status: "success", "unavailable", or "unsupported"
    - Coverage metadata identifying the NWS provider and fixed scope:
      "US National Weather Service active alerts by point (county and forecast zones); not
      exhaustive of all official products"
    - Authoritative alert records preserving official wording, instructions, classifications,
      times, issuing authority, and source identifiers
    - Deterministic severity/urgency ordering that retains every active alert
    - Future-onset watches and distinct ends versus expires times are retained
    - Per-call request correlation ID
    - No API key required (uses the public NWS API)

Args:
    location (str): City name or "City, Country"/"City, State, USA" location string
        Examples: "Tallahassee", "New York", "Miami, FL", "Honolulu"

Returns:
    WeatherAlertsResponse: Structured alert result containing:
        - location, country, coordinates, timezone (resolved IANA timezone or null)
        - provider: "NWS"
        - coverage: provider ("NWS"), scope, supported (true/false/null), and optional
          office, forecast_zone, and county metadata from the NWS point lookup
        - retrieved_at: UTC retrieval timestamp (RFC 3339 Z)
        - status: "success", "unavailable", or "unsupported"
        - alerts: ordered list of active alerts for "success" (empty list means no active alerts);
          null for "unavailable" and "unsupported"
        - request_id: per-call correlation identifier
        Each alert preserves: id, event, severity, urgency, certainty, headline, description,
        instruction, area_desc, status, message_type, sent, effective, onset, ends, expires,
        sender_name, source_url, source_id.

Status semantics:
    - "success": NWS support was verified for the point and the active-alert lookup completed.
      The alerts list may be empty. Only this verified success with an empty list supports saying
      "no active alerts reported by NWS as of <retrieved_at>".
    - "unavailable": NWS support could not be verified (coverage.supported is null) or the
      verified active-alert lookup failed, timed out, was malformed, or was oversized
      (coverage.supported is true). alerts is null. Say alerts could not be checked; do not
      present this as "no active alerts".
    - "unsupported": NWS reported the point as unsupported (valid InvalidPoint problem response;
      coverage.supported is false). alerts is null. Say no NWS alert provider supports this
      location; do not present this as "no active alerts".

Coverage and safety notes:
    - Coverage is based on NWS point support (county and forecast zones), not a country-name
      check. Do not infer that all countries, territories, or hazard categories are covered.
    - NWS does not provide every official product (for example SPC SEL text); report scoped
      coverage rather than promising exhaustive safety information.
    - Use the issuing authority's guidance and avoid claiming a location is safe solely because
      no alerts were returned.
    - Alert records preserve official wording without truncation; do not fabricate headlines,
      end times, or lower-severity classifications for unknown values.
    - `expires` is the information-expiry time and is distinct from the expected event end
      (`ends`); retain both without inventing an end time. A watch with a future `onset` is
      retained.

Raises:
    ToolError: "Invalid location" when location is empty/whitespace-only or over 100 characters;
      "Location not found" or "Geocoding service unavailable" when fresh geocoding fails before
      any NWS request. Malformed geocoding data and unexpected exceptions remain internal_error.

Notes:
    - Each call performs up to three uncached upstream requests: one fresh geocoding lookup plus
      up to two NWS requests (point verification, then active alerts). No NWS requests occur when
      location validation or geocoding fails.
    - NWS requests send the configured User-Agent and Accept: application/geo+json headers, use
      per-request 10s total / 5s connect timeouts, one overall 15s deadline, and a 2 MiB response
      cap. Oversized responses are treated as unavailable, never truncated.
    - Forecast responses contain no alert data and must not be used to claim "no alerts".
