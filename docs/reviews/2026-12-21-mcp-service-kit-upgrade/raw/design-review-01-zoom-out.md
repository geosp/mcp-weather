## Overall assessment

1. **Root cause:** Yes. The plan targets the actual cause — the v0.1.0 pin at both dependency references and adaptation to v0.4.1's configuration, transport, typed-output, and error contracts — rather than only documenting symptoms. The gaps below are in the migration's error-handling and verification details, not in its root-cause diagnosis.
2. **Simplicity:** No smaller equivalent change is obvious; `WeatherServerConfig` is a small override, and the offline in-process client is appropriate for a two-tool server. Verification is mostly proportionate, but there are missing checks (provider error causes, geocoding validation, CLI/env flag wiring, version resolution) and one weak guard specification.
3. **Placement:** Config belongs in `mcp_weather/config.py`, model consolidation belongs in the feature/shared modules, and tests belong under `tests/`. The missing geocoding request validation should live with `GeocodingRequest` in `mcp_weather/features/geocoding/models.py` or in a shared validator used by both tools.
4. **Failure modes:** No cache-format or concurrency changes are introduced, so production volume, retry, overlap, and data migration are largely unchanged. The main failure-handling defect is that provider `ToolError`s will still be classified incorrectly. Risks each need the listed fixes in place; two risk mitigations refer to tests or checks the tasks do not actually add.
5. **Rollout:** The deploy order and no-migration statement are present, but rollback does not cover runtime deployment references already moved to `v0.4.0`, and the plan does not flag that old tags cannot accept the new `--tool-discovery` flags.

## Findings

### 1. Major — Phase 02 task 2.3 / D4 / R6: provider `ToolError`s keep `__cause__` and will map to `internal_error`

- **Where:** `phases/02-typed-tool-contracts.md` task 2.3 (lines 37–40); `plan.md` R6 (line 99); `D4` (lines 137–142); `notes.md` d4 (lines 52–56).
- **What is wrong:** Task 2.3 says to remove `__cause__` from request-validation errors only. It tells the implementer to replace provider `ToolError` messages with fixed messages, but does not say to drop `from e` on the provider paths. Per the plan's own `notes.md` d4, `ToolError` with no explicit `__cause__` → `tool_error`; `ToolError` raised from another exception goes through the safe-wrapper checks and otherwise becomes `internal_error`. R6 requires an upstream Open-Meteo failure to return `tool_error`, so the plan's instruction leaves those paths returning `internal_error` if implemented literally.
- **Evidence:** `mcp_weather/weather_service.py:221` and `:224` use `raise ToolError(...) from e`; `mcp_weather/geocoding_service.py` (lines 394–397 after lint) uses `from e`. R6 requires upstream Open-Meteo failure to return `tool_error`. Task 2.3's wording does not cover these provider paths.
- **Smallest check:** Add a test for an upstream `ClientError` in both weather and geocoding paths asserting `isError` is true and `structuredContent.error.code == "tool_error"` with no cause and no upstream text. Update task 2.3 to explicitly remove `from e` on every `ToolError` that must map to `tool_error` while keeping diagnostic detail in logs.

### 2. Major — Phase 02 task 2.3 / R6: `geocode_location` has no request validation to convert

- **Where:** `phases/02-typed-tool-contracts.md` task 2.3; `plan.md` R6 (line 99); `notes.md` d4 (lines 63-68).
- **What is wrong:** R6 requires an empty, whitespace-only, or over-100-character location for either tool to return `tool_error` with a safe message. `get_hourly_weather` constructs `WeatherRequest`, which enforces these constraints, but the geocoding handler does not construct any request model and `GeocodingRequest` has no length or whitespace constraints. Task 2.3 says to convert request validation failures "in the tool handlers", but the geocoding handler has no validation to convert, and task 2.1 does not add constraints. Overlong or blank inputs will be sent to Open-Meteo and fail nondeterministically instead of producing `tool_error`. The plan must also make clear these checks stay in a handler/request model, not the FastMCP signature, or they would become `invalid_arguments`.
- **Evidence:** `mcp_weather/features/geocoding/tool.py:31-36` accepts a raw `str` and calls `geocoding_service.get_location_coordinates` without validation; `mcp_weather/features/geocoding/models.py` defines `GeocodingRequest` with only a description and no constraints/validator; `mcp_weather/weather_service.py:117-138` validates only weather.
- **Smallest check:** A parametrized contract test calling both tools with `""`, `"   "`, and `"x" * 101` through the in-process client, asserting `isError` and `tool_error` with the fixed message. Add the missing constraints/validator to `GeocodingRequest` (or shared validation) and have `geocode_location` construct/validate it before calling the service.

### 3. Major — Phase 02 task 2.1 / D3 / Assumptions: model consolidation breaks existing tests and is only partially specified

- **Where:** `phases/02-typed-tool-contracts.md` task 2.1 (lines 24–28); `plan.md` D3 (lines 130–135), Assumptions (lines 166–167).
- **What is wrong:** Task 2.1 says `mcp_weather/models.py` keeps `LocationData` in `mcp_weather/models.py` and re-exports **WeatherResponse** from the hourly feature "instead of redefining the duplicate classes." That implies deleting the other duplicated definitions (WeatherRequest, ForecastRequest, Measurement, WindData, Coordinates, LocationInfo, CurrentConditions, HourlyForecast), but only WeatherResponse is specified as re-exported. The existing test suite imports `CurrentConditions` and `HourlyForecast` from `mcp_weather.models`, and task 2.1 does not mention updating that test or re-exporting them. The assumption that "compatibility re-exports cover public imports" is untested and false for the current public imports.
- **Evidence:** `tests/test_weather_service.py:5` imports `CurrentConditions, HourlyForecast` from `mcp_weather.models`. Also `mcp_weather/weather_service.py` imports models from `mcp_weather.models`; `mcp_weather/features/hourly_weather/models.py` defines duplicate classes importing shared components. `pyproject.toml` `packages = ["mcp_weather"]` means mypy will not catch broken test imports.
- **Smallest check:** Either re-export every previously public model name from `mcp_weather.models` or update `tests/test_weather_service.py` and other in-repo imports; add `uv run pytest` to phase 02 task 2.1's verify.

### 4. Major — Phase 01 tasks 1.2–1.3 / R2, R3, R7: CLI flag and `MCP_AUTH_ENABLED=false` wiring is not verified

- **Where:** `phases/01-kit-and-transport.md` tasks 1.2 (lines 31–34), 1.3 (lines 36–39); `plan.md` R2/R3/R7.
- **What is wrong:** R2 explicitly requires `--tool-discovery dynamic` to work after CLI args are applied; R4/D5 allow `MCP_AUTH_ENABLED=false`; R3 requires `--no-auth` success and the auth-refusal default. Task 1.2 tests only `WeatherServerConfig` default and `MCP_TOOL_DISCOVERY=dynamic`; task 1.3 says only "HTTP success with auth disabled." Neither task says to test the CLI flags or the env-var path, nor names an assertion for the no-auth warning. A misspelled flag, a mismatch between `apply_cli_args_to_environment` and the field, or a broken subclass env override would pass planned tests and fail launch paths.
- **Evidence:** `notes.md` d2 relies on `apply_cli_args_to_environment` setting the environment before `AppConfig` is built; task 1.2 names only `MCP_TOOL_DISCOVERY=dynamic`; task 1.3 says only "HTTP success with auth disabled."
- **Smallest check:** Add a test that parses `--no-auth` and `--tool-discovery dynamic` with the kit parser, applies them, builds `AppConfig`, and asserts `server.auth_enabled is False` and `server.tool_discovery == "dynamic"`. Add a test that constructs an HTTP app with `MCP_AUTH_ENABLED=false`, and assert startup/warning behavior or name the manual check owner.

### 5. Minor — Phase 03 task 3.3: docs verification claims more than the task edits

- **Where:** `phases/03-tests-docs-release.md` task 3.3; `plan.md` R8, Risks.
- **What is wrong:** Task 3.3 updates README, QUICKSTART, and feature instructions then says `rg` checks show no stale `/mcp/`, MIT, or "Dictionary" references, but other committed files (`examples/kubernetes/README.md`, manifests READMEs, `setup-dev.sh`, `test-mcp.sh`, `examples/kubernetes/weather-mcp-mcp.yml`) retain stale HTTP launch examples and `/mcp/` references. Either include them or narrow the check scope.
- **Smallest check:** Add those files to task 3.3 and run stale-pattern checks over the whole repository.

### 6. Minor — Rollout & rollback: runtime rollback and old-tag compatibility are incomplete

- **Where:** `plan.md` Rollout & rollback; phase 01 task 1.4; phase 03 task 3.4.
- **What is wrong:** Task 3.4 changes docs/compose example version references to `v0.4.0` before the tag exists; and once operators set `MCP_WEATHER_VERSION` or Kubernetes image/git references to `v0.4.0`, reverting merge commits does not undo those references. Also when phase 1 adds `--tool-discovery eager` to compose/manifests while the documented `MCP_WEATHER_VERSION=v0.3.0` path still exists, that old tag cannot accept the flag. State deployment rollback and pre-tag window.
- **Evidence:** `compose.yaml:10`, `:33`; README release usage; K8s manifests image refs; kit v0.1.0 CLI has no `--tool-discovery` flag.

### 7. Minor — Phase 03 task 3.1 / notes d6: HTTP guard does not intercept imported `ClientSession` bindings

- **Where:** `notes.md` d6; phase 03 task 3.1.
- **What is wrong:** Modules import `ClientSession` by value, so patching `aiohttp.ClientSession` after import does not replace module globals. Specify patching each module's imported symbol or a lower network boundary and include a guard self-test.
- **Evidence:** `mcp_weather/weather_service.py:11`, `mcp_weather/geocoding_service.py:10`, `mcp_weather/features/geocoding/tool.py:11`.

### 8. Minor — Phase 03 task 3.1 / R1 / Risks: R1 resolution has no automated test

- **Where:** `plan.md` Risks; R1; R7; phase 01 task 1.1; phase 03 task 3.1.
- **What is wrong:** Risks says version drift is mitigated by "assert versions in R1 tests," and R7 requires the suite to cover R1 resolution, but no task adds such a test; task 1.1 only prints versions manually. Add a small test asserting `mcp-service-kit` 0.4.1 and FastMCP in `[4.1.3, 4.3)`.

### 9. Minor — Phase 03 task 3.3 / R8: Unlicense correction has no decision

- **Where:** `plan.md` R8, Risks, D7; `QUICKSTART.md`; `docs/decision-log.md`.
- **What is wrong:** R8 changes QUICKSTART's MIT wording to the Unlicense because `LICENSE` is already Unlicense; no decision records that this is a documentation correction, not a license change. Add a sentence to D7/R8.

### Nits

- `phases/02-typed-tool-contracts.md` tasks 2.3 and 2.4 both write `tool_error` for the same paths? Actually 2.3 and 2.4 verify overlapping; fold focused path checks into `tests/test_contract.py`.
- `phases/01...` task 1.4 verification `rg` matches `/mcp` as well as `/mcp/`;
  check `/mcp/` separately and assert per-file contents.
- `plan.md` R4 says `.vscode/mcp.json` passes `--no-auth` and requests eager discovery, but it only holds a URL/comment; clarify that `.vscode/mcp.json` only has the client URL and comment.
- `AGENTS.md` requires updating the project status line whenever a plan closes; add that to task 3.5/Impact.
