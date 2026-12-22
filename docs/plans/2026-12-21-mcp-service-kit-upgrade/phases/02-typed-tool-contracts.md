---
phase: 2
title: Typed tool contracts and error envelopes
status: done
branch: feat/3-typed-tool-contracts
base: e9d095d2564e6a5fc75a6d1f243952713dd48d72
delivers: [R5, R6]
design_review: { status: passed, rounds: 2, last: 2026-12-21 }
impl_review: { status: passed, rounds: 1, last: 2026-12-21 }
approved: 2026-12-21
---

# Phase 02 · Typed tool contracts and error envelopes

## Goal

Both tools return canonical typed models whose wire results validate against their output schemas,
and every failure path carries the right kit error code with fixed safe text.

## Tasks

### 1. Canonical models

- [x] 2.1 Move the validated location field into `LocationRequest` in `shared/models.py`; make
  `features/hourly_weather/models.py` own `WeatherRequest`, `ForecastRequest`,
  `CurrentConditions`, `HourlyForecast`, `WeatherResponse`; make
  `features/geocoding/models.py` own `GeocodingRequest(LocationRequest)` and `GeocodingResponse`
  with `Coordinates`; update `weather_service.py` and `geocoding_service.py` imports; make
  `mcp_weather/models.py` keep `LocationData` and re-export every previously public model name
  (`Measurement`, `WindData`, `Coordinates`, `LocationInfo`, `WeatherRequest`, `ForecastRequest`,
  `CurrentConditions`, `HourlyForecast`, `WeatherResponse`) (R5, D3). Verify: `uv run mypy` and
  `uv run pytest tests/test_weather_service.py tests/test_geocoding_service.py` pass, and an import
  check confirms `mcp_weather.models.WeatherResponse is mcp_weather.features.hourly_weather.models.WeatherResponse`.

- [x] 2.2 Change `get_hourly_weather` to return `WeatherResponse` and `geocode_location` to return
  `GeocodingResponse`, both directly: validate through `WeatherRequest`/`GeocodingRequest`, map
  `LocationData` into `GeocodingResponse` (with `Coordinates`), remove `model_dump()` and manual
  dicts, and update feature `instructions.md` return sections (R5, D4, D6). Verify:
  `uv run mypy` passes and handler annotations are the canonical models.

### 2. Error mapping and tests

- [x] 2.3 In both handlers validate through the request model, catch `pydantic.ValidationError`
  (replacing/ordering the old `except ValueError` branch), and raise `ToolError("Invalid location")`
  with `from None`. In `weather_service.py` and `geocoding_service.py`, map every handled provider
  failure (`ClientError`, timeout failures including `TimeoutError`, non-200, geocoder miss) to
  `ToolError` with `"Weather service unavailable"`, `"Geocoding service unavailable"`, or
  `"Location not found"` and `from None`; let unexpected exceptions (including malformed provider
  records) propagate for kit `internal_error`; keep diagnostics in logs (R6, D4). Verify: focused
  provider tests cover invalid input, network/timeout failures, and unexpected exceptions with fixed
  `ToolError` messages; contract tests cover wire codes/messages for both tools.

- [x] 2.4 Add `pytest-asyncio` to `[dependency-groups].dev` and `asyncio_mode = "auto"` to pytest
  options; relock with `uvx --from uv==0.13.5 uv lock`. Add `tests/test_contract.py` building apps
  with `WeatherMCPServer.create_mcp_app()` (not a bare FastMCP server) and monkeypatched service
  methods for eager listing, dynamic discovery via `search_tools`/`call_tool`, typed outputSchema
  validation and field names for both tools, and wire error codes: missing/non-string argument →
  `invalid_arguments`; empty/whitespace/over-100-character location for both tools, geocoder miss,
  and upstream failure → `tool_error` with fixed messages; unexpected handler exception →
  `internal_error` with generic bounded text (R5, R6, R7, D6). Verify:
  `uvx --from uv==0.13.5 uv lock --check` and `uv run pytest tests/test_contract.py`.

- [x] 2.5 Add `tests/test_provider_errors.py` using a fake aiohttp session/response for both
  services: non-200 with an upstream body, `ClientError`/`TimeoutError`, and an unexpected exception;
  assert `ToolError.__cause__ is None`, the exact fixed safe messages, no raw location/upstream
  text, and that unexpected exceptions propagate to the kit as `internal_error` (R6, D4, D6).
  Test malformed cached records and malformed fresh provider results as well. Verify:
  `uv run pytest tests/test_provider_errors.py`.

## Rollout

None beyond the plan's Rollout & rollback.
