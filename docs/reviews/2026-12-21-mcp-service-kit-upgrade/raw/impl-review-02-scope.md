## Scope review — Phase 02 (`e9d095d..1b8fdae`)

No rate limit, budget, window, lock, counter, checkpoint, or cache-policy mechanism is changed in this diff. The only bounded resource is the 100-character location limit, which is enforced per request in both handlers through LocationRequest (shared/models.py:74-96) and re-checked per call in WeatherService._validate_location (weather_service.py:115-136); geocoding cache key/serialization scope is unchanged (geocoding_service.py:419-434); LocationData re-export preserves identity and dict format. Scopes match.

### Findings

1. **Major — Broad ValidationError handler conflates response-model validation with bad user input**
   - Location: features/hourly_weather/tool.py:33-48, features/geocoding/tool.py:29-52
   - Requirement: R6, D4.
   - Scenario: valid location but malformed API payload (current.temperature_2m object) -> Measurement/WeatherResponse raises pydantic.ValidationError inside get_weather; handler catches it and returns tool_error/"Invalid location" instead of internal_error. Likewise corrupted cached LocationData (latitude null) -> Coordinates ValidationError mapped to Invalid location.
   - Evidence: try wraps entire handler body including GeocodingResponse and service call; only request validation should map to Invalid location (notes d4). Expose with wire test returning LocationData(latitude="bad") asserting internal_error; narrow ValidationError catch to request construction.

2. **Minor — R5 dynamic-mode coverage missing for geocode_location** (tests/test_contract.py:132-153).
3. **Minor — R6 wire error contracts not tested for geocode_location on several branches** (tests/test_contract.py:156-217): invalid_arguments, upstream failure, unexpected exception only weather.
4. **Nit — LocationData relocated to location_data.py despite D3 wording; public imports work; acceptable structural deviation or keep class in models.py.**
5. **Nit — hourly instructions Raises line omits reachable "Geocoding service unavailable"; geocoding instructions has no Raises section.**
6. **Nit — ForecastRequest lost json_schema_extra example with days.**
7. **Nit — tests import jsonschema without declaring in dev group.**
