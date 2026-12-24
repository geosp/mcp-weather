Get coordinates and timezone information for a location.

This tool converts a city or address into geographic coordinates and timezone,
useful for mapping applications, travel planning, and local time calculations.

Examples:
- "Paris, France"
- "Tokyo"
- "New York, NY"
- "Vancouver, BC, Canada"

Args:
    location: The location to geocode (city name, address, etc.)

Returns:
    GeocodingResponse: Structured location data with:
        - location: Resolved location name
        - country: Country where the location is situated
        - coordinates: Latitude and longitude
        - timezone: Timezone identifier for the location
        - request_id: Per-call correlation identifier

Raises:
    ToolError: "Invalid location" when location is empty, whitespace-only, or over 100 characters; "Location not found" when no match is found; "Geocoding service unavailable" for provider failures
    Malformed provider records are unexpected errors and return internal_error.
