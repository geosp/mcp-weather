## Failure-lens review — phase 02

Reviewed `e9d095d..1b8fdae` against R5/R6, Decisions D3/D4, tasks 2.1–2.5.

### Long-running units and persisted state
- get_hourly_weather handler: awaits get_weather (ClientSession, geocode cache get/put, HTTP get, text/json), builds WeatherResponse. Only persisted state is geocoding cache put. Cancellation (BaseException) propagates; kit restores contextvars in finally. Overlapping runs write same shape atomically per key in MemoryStore; Redis wrapper degrades to null on outage.
- geocode_location handler: validates GeocodingRequest, opens ClientSession, awaits get_location_coordinates (cache get, upstream, cache put), builds GeocodingResponse. Same persistence timing.
- Gap: malformed/poisoned cache entries are never replaced.

### Findings
1. **Major — R6/D4: response-model ValidationError is misreported as "Invalid location"**
   - Location: features/hourly_weather/tool.py:46-48, features/geocoding/tool.py:50-52; response construction geocoding/tool.py:38-46, weather_service.py:332-345.
   - Failure scenario: upstream 200 with e.g. `current.time = null` makes CurrentConditions/WeatherResponse raise pydantic.ValidationError inside get_weather; broad except returns tool_error/"Invalid location" instead of internal_error. Same for geocode with null/non-numeric LocationData. Bad upstream value may already be cached, so retries reproduce it.
   - Evidence: reproduced wire result `{'error': {'code': 'tool_error', 'message': 'Invalid location'}}`; kit maps only non-ToolError to internal_error. Scope except ValidationError to request-model construction only.

2. **Minor — R5/R7: dynamic-mode test doesn't verify geocode_location typed output** (`tests/test_contract.py:105-119`). Add dynamic call_tool for geocode and validate schema/fields.

3. **Minor — R6/D4: malformed/poisoned cache entry never evicted or overwritten** (`geocoding_service.py:420-434`, `location_data.py:44-60`). Missing latitude/longitude/name or null coordinate makes from_dict raise or Coordinates fail ValidationError; failure repeats every retry because bad entry stays cached. Expose by seeding MemoryStore with `{"latitude": None, ...}` and calling get_location_coordinates twice.

### Nits
- `tests/test_contract.py:120-131` invalid_arguments schema test only calls get_hourly_weather.
- `mcp_weather/location_data.py` moves LocationData out of models.py despite D3 wording; public imports still work.
- Provider ToolErrors raised without literal from None but raised outside except blocks, so __cause__ is None and kit ignores __context__; D4 holds.
