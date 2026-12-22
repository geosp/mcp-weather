## 1. Promise inventory (R5, R6, Decisions)

- R5 get_hourly_weather returns WeatherResponse directly; enforced tool.py:32-44; test_contract.py:88-113.
- R5 geocode_location returns GeocodingResponse directly; enforced geocoding/tool.py:28-48; tests 115-129, 233-240.
- R5 eager outputs validate against outputSchema and field names; tests 88-129.
- R5 dynamic calls work via search_tools/call_tool; tests 132-152 (only get_hourly_weather).
- D3 shared components/feature models/reexports; tests only pin CurrentConditions/HourlyForecast.
- R6 invalid_arguments; tests 155-166 (only get_hourly_weather).
- R6 invalid locations -> tool_error "Invalid location"; tests 169-183 both tools.
- R6 geocoder miss -> tool_error "Location not found"; tests provider 94-102, wire 186-199.
- R6 upstream ClientError/non-200 -> fixed messages, cause None; provider tests.
- R6 unexpected exception -> internal_error generic bounded text; wire test only weather.
- D4 ToolError without cause -> tool_error; provider tests.

## 2. Universal claims checked
Every provider branch uses fixed messages and from None; all previously public model names re-exported. Both tools code applies, but tests omit geocode dynamic/invalid_arguments/unexpected-exception wire coverage.

## 3. Observability
Kit middleware runs via create_mcp_app; provider fakes observe cause/message/propagation. Gap: internal_error test does not assert generic bounded wording.

## 4. Reuse and placement
LocationRequest reuses shared base; old duplicate WeatherRequest removed. LocationRequest duplicates WeatherService._validate_location (shared/models.py:74-96 vs weather_service.py:115-135); test helpers duplicate bootstrap.

## Findings

### 1. Major — Broad `except ValidationError` maps non-request validation failures to `"Invalid location"`
- **Location:** `mcp_weather/features/hourly_weather/tool.py:33-48`, `mcp_weather/features/geocoding/tool.py:29-52`
- **Requirement/Decision:** R6, D4.
- **Failure scenario:** A valid location returns malformed API data (e.g., non-numeric temperature) or cached LocationData has invalid latitude; WeatherResponse/Coordinates construction raises pydantic.ValidationError and the broad except converts it to ToolError("Invalid location") -> tool_error instead of internal_error.
- **Evidence:** try block begins before request validation and wraps service call and GeocodingResponse construction; D4 says unexpected non-ClientError exceptions propagate.
- **How to expose:** Fake service returns LocationData(latitude="not-a-number"); wire call returns tool_error/"Invalid location"; should be internal_error. Fix by constructing/validating request model outside the broad try or narrowing the ValidationError catch.

### 2. Minor — Wire tests omit geocode_location for dynamic mode, invalid_arguments, unexpected exception
- **Location:** tests/test_contract.py:132-152, 155-166, 218-230.
- R5/R6 require both tools; a geocode regression could pass eager test because field set matches; dynamic and argument validation untested for geocode.

### 3. Minor — Re-export compatibility barely pinned
- **Location:** mcp_weather/models.py:7-33; tasks 2.1 asks identity check. Removing LocationInfo/WeatherResponse or changing class identity would not fail tests.

### 4. Minor — Duplicate location validation in WeatherService._validate_location
- **Location:** shared/models.py:74-96 vs weather_service.py:115-135; boundary differs on padding before max-length check.

### 5. Minor — Unexpected-exception test does not pin generic bounded text
- **Location:** tests/test_contract.py:218-230; asserts only SECRET_RUNTIME absent, not generic wording or length <=500.

### 6. Nit — LocationData moved to mcp_weather/location_data.py though D3 says models.py keeps it (re-exported).
### 7. Nit — Test helper duplication (build_app vs make_server; service helpers).
### 8. Nit — jsonschema imported in test but not declared in dev group.
### 9. Nit — ForecastRequest loses its days schema example.
