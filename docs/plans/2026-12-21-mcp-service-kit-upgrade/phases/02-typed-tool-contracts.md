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

Both tools return canonical Pydantic models directly so their wire output validates against the
advertised outputSchema, and failures carry the right structured error code with safe text.

## Tasks

### 1. Canonical models

- [ ] 2.1 Make feature models canonical: keep shared components in `shared/models.py`, use
  `Coordinates` in `GeocodingResponse`, update `weather_service.py` and `geocoding_service.py`
  imports, and make `mcp_weather/models.py` keep `LocationData` and re-export `WeatherResponse`
  instead of redefining the duplicate classes (R5, D3). Verify: `uv run mypy` passes and an import
  check confirms `mcp_weather.models.WeatherResponse is mcp_weather.features.hourly_weather.models.WeatherResponse`.

- [ ] 2.2 Change `get_hourly_weather` to return `WeatherResponse` and `geocode_location` to return
  `GeocodingResponse` directly, without `model_dump()` or a manual dict; update the feature
  `instructions.md` return descriptions (R5, D4). Verify: `uv run mypy` passes and the handlers'
  return annotations are the canonical models.

### 2. Error mapping

- [ ] 2.3 Convert request validation failures in the tool handlers to `ToolError` with fixed safe
  messages and no explicit `__cause__`; replace provider `ToolError` messages that interpolate
  the raw location or upstream response text with fixed messages, keeping detail in logs (R6, D4).
  Verify: a focused test calls each path and gets `tool_error` with no raw input or response text.

- [ ] 2.4 Add `pytest-asyncio` to `[dependency-groups].dev` and set `asyncio_mode = "auto"` in
  pytest options, then add `tests/test_contract.py` using the in-process FastMCP client with
  monkeypatched service methods for eager listing, dynamic discovery via `search_tools`/`call_tool`,
  typed outputSchema validation for both tools, unchanged field names, and the error codes
  `invalid_arguments`, `tool_error`, and `internal_error` (R5, R6, D6). Verify:
  `uv lock` check and `uv run pytest tests/test_contract.py`.

## Rollout

None beyond the plan's Rollout & rollback.
