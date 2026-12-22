---
phase: 2
title: Typed tool contracts and error envelopes
status: draft
branch: null
base: null
delivers: [R5, R6]
design_review: { status: none, rounds: 0, last: null }
impl_review: { status: none, rounds: 0, last: null }
approved: null
---

# Phase 02 · Typed tool contracts and error envelopes

## Goal

Both tools return canonical typed models whose wire results validate against their output schemas,
and every failure path carries the right kit error code with fixed safe text.

## Tasks

### 1. Canonical models

- [ ] 2.1 Move the validated location field/validator into `LocationRequest` in
  `shared/models.py`; make `features/hourly_weather/models.py` own `WeatherRequest`,
  `ForecastRequest`, `CurrentConditions`, `HourlyForecast`, `WeatherResponse`;
  `features/geocoding/models.py` own `GeocodingRequest(LocationRequest)` and
  `GeocodingResponse` with `Coordinates`; update `weather_service.py` and `geocoding_service.py`
  imports; make `mcp_weather/models.py` keep `LocationData` and re-export every previously public
  model name (`Measurement`, `WindData`, `Coordinates`, `LocationInfo`, `WeatherRequest`,
  `ForecastRequest`, `CurrentConditions`, `HourlyForecast`, `WeatherResponse`) (R5, D3). Verify:
  `uv run mypy` and `uv run pytest tests/test_weather_service.py tests/test_geocoding_service.py`
  pass, and an import check shows `mcp_weather.models.WeatherResponse is mcp_weather.features.hourly_weather.models.WeatherResponse`.

- [ ] 2.2 Change `get_hourly_weather` to return `WeatherResponse` and `geocode_location` to return
  `GeocodingResponse` directly: validate through `WeatherRequest`/`GeocodingRequest`, map
  `LocationData` to `GeocodingResponse` (with `Coordinates`), remove `model_dump()` and manual
  dicts, and update feature `instructions.md` return sections (R5, D4). Verify: `uv run mypy`
  passes and the handlers' annotations are the canonical models.

### 2. Error mapping and contract tests

- [ ] 2.3 In both handlers catch request-model `ValidationError` and raise `ToolError` with fixed
  safe messages (`"Invalid location"`) and `from None`; in `weather_service.py` and
  `geocoding_service.py` replace provider messages that quote raw location or upstream text with
  fixed messages and remove `from e` (`from None`) so they classify as `tool_error`; keep
  diagnostics in logs (R6, D4). Verify: focused tests call both tools with invalid and failing
  upstream paths and assert codes and fixed messages.

- [ ] 2.4 Add `pytest-asyncio` to `[dependency-groups].dev` and `asyncio_mode = "auto"` to pytest
  options; add `tests/test_contract.py` using the in-process FastMCP client with monkeypatched
  service methods for eager listing, dynamic discovery through `search_tools`/`call_tool`, typed
  outputSchema validation and field names for both tools, and error codes: missing/non-string
  argument → `invalid_arguments`; empty/whitespace/over-100-character location for both tools,
  geocoder miss, and upstream failure → `tool_error` with fixed messages; unexpected exception →
  `internal_error` with generic bounded text (R5, R6, D6, R7). Verify:
  `uvx --from uv==0.13.5 uv lock --check`, `uv lock`, and `uv run pytest tests/test_contract.py`.

## Rollout

None beyond the plan's Rollout & rollback.
