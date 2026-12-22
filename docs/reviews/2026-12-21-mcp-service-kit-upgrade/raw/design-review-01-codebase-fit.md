No ADRs are in force (`docs/adrs/README.md:8`: "There are no ADRs yet").

## Findings

### 1. Major — Phase 02 task 2.3, D4, R6: provider `ToolError`s keep `__cause__` and will map to `internal_error`
- **Where:** `/home/geo/develop/projects/mcp-weather/docs/plans/2026-12-21-mcp-service-kit-upgrade/phases/02-typed-tool-contracts.md` task 2.3; `plan.md` D4/R6.
- **What is wrong:** Task 2.3 only removes the explicit `__cause__` from request-validation errors. The provider failures currently raised with `from e` are not told to drop their cause, and `notes.md` d4 says a `ToolError` raised from another exception "goes through the safe-wrapper checks and otherwise becomes `internal_error`." Those paths are supposed to produce `tool_error` under R6.
- **Evidence:** `/home/geo/develop/projects/mcp-weather/mcp_weather/weather_service.py:221` and `:224`, and `/home/geo/develop/projects/mcp-weather/mcp_weather/geocoding_service.py:394` and `:397` all use `from e`. R6 requires upstream Open-Meteo failure to return `tool_error`. Task 2.3 only says to replace messages, not to remove the provider causes.

### 2. Major — Phase 02 task 2.3 / R6: `geocode_location` has no request validation to convert
- **Where:** `/home/geo/develop/projects/mcp-weather/docs/plans/2026-12-21-mcp-service-kit-upgrade/phases/02-typed-tool-contracts.md` task 2.3; `mcp_weather/geocoding_service.py` passes raw location to `geocode_location` and builds a manual dict.
- **What is wrong:** R6 requires empty, whitespace-only, and over-100-character locations to produce `tool_error` with a safe message. Task 2.3 says to "convert request validation failures in the tool handlers", but `geocode_location` has no `WeatherRequest` equivalent and does not validate at all. The task therefore leaves the required behavior unimplemented.
- **Evidence:** `mcp_weather/geocoding_service.py:394` and `:397` use `from e` for weather/geocoding provider errors. `mcp_weather/features/geocoding/tool.py` builds a dict from `LocationData`; no validation exists there or in `GeocodingService`. Task 2.3 only mentions removing causes from request-validation errors; it neither names a `GeocodingRequest`/constraint change nor tells task 2.2 to add it.

### 2. Major — R6.1: argument-validation vs handler-error boundary is undefined; handler validation cannot be tested as written
- **Where:** `plan.md` R6 and D4.
- **What is wrong:** R6 requires empty/whitespace/over-100-character locations to return `tool_error`, while D4 talks about "invalid request input" raising `ToolError`. The plan does not say whether these checks happen in FastMCP input schema (which maps to `invalid_arguments`) or in a handler/request model (which maps to `tool_error`). An implementer could add `constr(max_length=100)` to the tool signature and get `invalid_arguments` for an input R6 says must return `tool_error` (or vice versa). It also never says how missing/non-string arguments are distinguished from semantic validation failures.
- **Evidence:** `plan.md` R6 line 99 and D4 line 138. `notes.md` d4 explains the kit mapping, but the plan never binds each user-facing failure to a layer.

### 3. Major — D3, R5: removing duplicate models breaks an existing test import and contradicts the compatibility claim
- **Where:** `plan.md` D3/Assumptions, `notes.md` d3, phase 02 phase text.
- **What is wrong:** `notes.md` d3 says `mcp_weather.models` re-exports `LocationData` and `WeatherResponse` for compatibility. `mcp_weather/models.py` currently defines `CurrentConditions`/`HourlyForecast` as well, and `mcp_weather/geocoding_service.py` imports `LocationData` from it. `tests/test_weather_service.py` imports `CurrentConditions` and `HourlyForecast` from `mcp_weather.models`. Removing those class definitions while only re-exporting `WeatherResponse` breaks that test; the Assumptions claim compatibility re-exports cover public imports without listing which names/nodes stay importable. The plan does not state whether `mcp_weather.models` keeps duplicate definitions, re-exports every previously public name, or updates tests/imports.
- **Evidence:** `mcp_weather/models.py` defines all classes; `tests/test_weather_service.py:5` imports `CurrentConditions`, `HourlyForecast` from `mcp_weather.models`; `mcp_weather/weather_service.py` imports from `mcp_weather.models`, while `mcp_weather/features/hourly_weather/models.py` defines duplicates importing components from `mcp_weather.shared.models`. `notes.md` d3 calls for consolidation but does not name these existing imports.

### 4. Major — R3, R4, R8, Rollout: `/mcp` endpoint mechanism is unstated and only client paths mention it
- **Where:** `plan.md` R3/R4/R8.
- **What is wrong:** The server is expected to serve MCP at `/mcp`, but no requirement says whether that is a kit or FastMCP default or needs configuration. R4 and R8 only change client URLs, so an implementer does not know whether server code must set it.
- **Evidence:** `server.py` has no path configuration; kit 0.4.1's `http_endpoint_url()` uses the FastMCP streamable HTTP path `/mcp` by default. The plan should state this relies on the kit/FastMCP default (no server code changes) or add a task to set/verify it.

### 5. Major — R3, R7: launch-path flags are required in three spellings and env-var behavior is untested
- **Where:** `plan.md` R3/R4/R7; phase 01 task 1.3.
- **What is wrong:** Launch paths pass `--no-auth` and eager discovery flags; task 1.3 tests only the default auth refusal and disabled-auth success without requiring the `MCP_AUTH_ENABLED=false` env-var path, and task 1.2 tests `MCP_TOOL_DISCOVERY=dynamic` but not `--tool-discovery dynamic`. A misspelled env var or CLI-flag precedence bug would pass inspection and fail at runtime. Also `--tool-discovery` is not shown to exist in the v0.4.1 installed CLI in task 1.1.
- **Evidence:** `plan.md` R2/R3/R4; `phase 01` tasks 1.2 and 1.3. `server.py` uses `create_main_with_modes`; kit 0.4.1 adds `--tool-discovery` and maps `--no-auth` to `MCP_AUTH_ENABLED=false`.

### 6. Minor — Phase 02 task 2.1: model layout target is ambiguous
- **Where:** `plan.md` D3; `notes.md` d3; phase 02 task 2.1.
- **What is wrong:** D3 says "components live in `shared/models.py`" but does not name which components move there, and "tools return feature models" is not precise about whether `WeatherRequest`/`GeocodingRequest` validation moves from `mcp_weather.models` to feature models. A reader cannot reconstruct the final import graph from the plan without notes.
- **Evidence:** `plan.md` D3 line 130; `notes.md` d3; current `mcp_weather/models.py` and feature model files.

### 7. Minor — Phase 02 task 2.2: `geocode_location` currently returns dict from `LocationData` and has no typed contract test yet
- **Where:** phase 02 task 2.2; R5/R6.
- **What is wrong:** Task 2.2 says `geocode_location` returns `GeocodingResponse`, but `GeocodingService.get_location_coordinates` returns `LocationData`; the plan does not mention the mapping or which fields map to `coordinates`. R5 also requires unchanged field names; without an explicit mapping description, the contract may drift.
- **Evidence:** `mcp_weather/geocoding_service.py` returns `LocationData`; `mcp_weather/features/geocoding/tool.py` currently maps it to a dict; `features/geocoding/models.py` defines `GeocodingResponse` with `dict[str, float]` coordinates.

### 8. Minor — Phase 01 task 1.4: launch path inventory is incomplete and verification regex is weak
- **Where:** phase 01 task 1.4; R4.
- **What is wrong:** The task updates `compose.yaml`, `run-server.sh`, Kubernetes manifests, and `.vscode/mcp.json`, but the repo also has other HTTP launch instructions (README/QUICKSTART handled later, `setup-dev.sh`, `test-mcp.sh`, K8s README registrations). The verification `rg` pattern `/mcp` also matches `/mcp/`, so it does not prove the trailing slash is gone. Clarify whether other docs are covered by R8 or add them to the launch-path task.
- **Evidence:** `setup-dev.sh`, `examples/kubernetes/*README.md`, `test-mcp.sh`, and existing docs reference HTTP URLs and commands.

### 9. Minor — Phase 01 task 1.3: startup tests don't state the assert for `/mcp` or no-auth warning
- **Where:** phase 01 task 1.3; R3.
- **What is wrong:** R3 requires the no-auth server to "serve MCP at `/mcp` and log the no-auth warning." Task 1.3 says "HTTP success with auth disabled and the `/mcp` endpoint URL", which tests app creation/URL helper but does not say how the server startup log/warning or actual `/mcp` path is observed. For a unit test in-process HTTP serving may not be started; specify whether the test asserts `http_endpoint_url()` ends in `/mcp` and whether the warning is asserted via `caplog` or left to the manual smoke check.
- **Evidence:** `phase 01` task 1.3; `server.py` log warning comes from kit.

### 10. Minor — Phase 03 task 3.3: docs verification claims broader than edits
- **Where:** phase 03 task 3.3; R8; `plan.md` Risks.
- **What is wrong:** Task 3.3 says `rg` checks show no stale `/mcp/`, MIT, or "Dictionary" references, but it only edits README/QUICKSTART/feature instructions; other docs and scripts (K8s READMEs, setup-dev.sh, test-mcp.sh, examples) may retain stale content and fail the verification. Either include them in the task or narrow the check claim.
- **Evidence:** current repo files including `QUICKSTART.md`, `README.md`, `examples/kubernetes/...`, `setup-dev.sh`, `test-mcp.sh`.

### 11. Minor — Phase 03 task 3.1: `notes.md` d6's suggested HTTP guard does not intercept imported `ClientSession` bindings
- **Where:** `notes.md` d6; phase 03 task 3.1.
- **What is wrong:** Notes suggest replacing `aiohttp.ClientSession` with a guard, but modules import `ClientSession` by value (`from aiohttp import ClientSession`) before the fixture patches `aiohttp.ClientSession`; the patch will not intercept those bindings. The plan should say to patch each module's imported symbol or a lower network boundary, and to self-test the guard.
- **Evidence:** `mcp_weather/weather_service.py:11`, `mcp_weather/geocoding_service.py:10`, `mcp_weather/features/geocoding/tool.py:11`.

### 12. Minor — Phase 03 task 3.1 / R7: R1 resolution and configuration overrides need automated coverage
- **Where:** phase 03 task 3.1; phase 01 tasks 1.2, 1.3; R1/R7.
- **What is wrong:** R7 requires tests covering R1 resolution and the `--tool-discovery dynamic` / auth-env paths, but the phase tasks only provide manual version-print checks and partial config tests. Add tests asserting package metadata versions and CLI/env precedence so CI catches drift.
- **Evidence:** phase files tasks 1.1, 1.2, 1.3, 3.1.

### 13. Minor — Phase 01 task 1.4 / R4/R8: `compose.yaml` host port and docs mismatch
- **Where:** phase 01 task 1.4; `compose.yaml`; README.md.
- **What is wrong:** Task 1.4 says change the URL comment to `http://localhost:3000/mcp`, but `compose.yaml` maps host port `${MCP_PORT:-3001}:3000` and README mentions both 3000 and 3001; the plan should preserve/align the documented host port (3001 in compose) so operator instructions are not wrong.
- **Evidence:** `compose.yaml:5`, `:16`, `:35`; README sections around HTTP run instructions.

### 14. Minor — R5 wording: geocoding service returns `LocationData`, not a canonical feature response
- **Where:** `plan.md` R5; phase 02 task 2.2.
- **What is wrong:** R5 says service results are "instances of the canonical feature models" returned directly, but `GeocodingService.get_location_coordinates` returns `LocationData`; the handler must construct `GeocodingResponse` from it. Clarify the mapping task.
- **Evidence:** `mcp_weather/geocoding_service.py` returns `LocationData`.

### 15. Minor — R8/Risks: Unlicense correction has no decision
- **Where:** `plan.md` R8, Risks, Decisions.
- **What is wrong:** R8 requires QUICKSTART to state the Unlicense and Risks calls MIT wording stale, but no decision records that this fixes docs to the existing LICENSE (Unlicense) rather than changing the license.
- **Evidence:** `LICENSE` is Unlicense; `QUICKSTART.md` says MIT.

### 16. Minor — D7: version bump has no automated check
- **Where:** `plan.md` D7; phase 03 task 3.4.
- **What is wrong:** Version bump to 0.4.0 is verified only by a manual print command; a pytest test or CI check reading metadata would catch a missed bump before tagging.
- **Evidence:** `pyproject.toml:3` currently 0.3.0; phase 03 task 3.4.

### Nits

- `notes.md` d6: says 54 tests are "for the CI gate"; actual count is 41 project helper/gate tests total and 54 is not separated clearly.
- `phase 01` task 1.4: the `rg` pattern `/mcp` also matches `/mcp/`, so the verification does not prove there is no trailing slash; search for `/mcp/` separately.
- `phase 03` task 3.2: `uv run mypy` does not check `tools/test_weather_mcp_client.py` because `pyproject.toml` sets `packages = ["mcp_weather"]`; run mypy on the file explicitly or skip that claim.
- `phase 01` task 1.4: in `run-server.sh`, put the default `--tool-discovery eager` before `"$@"` so an operator can override with `--tool-discovery dynamic`.
- `AGENTS.md:9` requires updating the project status line whenever a plan closes; the plan's Impact/tasks omit that update.
